import * as vscode from 'vscode';
import { BackendClient } from './backendClient';
import { ConflictLensProvider } from './ui/conflictLens';
import { ConflictPanelProvider } from './ui/conflictPanel';
import { ClassifiedConflict } from './models/types';

let backendClient: BackendClient;
let statusBarItem: vscode.StatusBarItem;
let lensProvider: ConflictLensProvider;
let panelProvider: ConflictPanelProvider;

export function activate(context: vscode.ExtensionContext) {
    console.log('MergeMinD extension is now active');

    const config = vscode.workspace.getConfiguration('semanticResolver');
    const port = config.get<number>('backendPort', 7878);
    backendClient = new BackendClient(port);

    // Initialize UI components
    lensProvider = new ConflictLensProvider();
    panelProvider = new ConflictPanelProvider();
    statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    statusBarItem.command = 'mergemind.conflictView.focus';

    // Register UI Providers
    context.subscriptions.push(
        vscode.languages.registerCodeLensProvider({ language: 'python' }, lensProvider),
        vscode.window.registerTreeDataProvider('mergemind.conflictView', panelProvider)
    );

    // Subscriptions
    context.subscriptions.push(
        statusBarItem,
        vscode.window.onDidChangeActiveTextEditor(editor => {
            if (editor) { analyzeConflicts(editor.document); }
        }),
        vscode.workspace.onDidSaveTextDocument(doc => analyzeConflicts(doc)),
        vscode.workspace.onDidChangeTextDocument(e => {
            if (vscode.window.activeTextEditor && e.document === vscode.window.activeTextEditor.document) {
                // Throttle maybe? For now just re-analyze if markers changed
                if (e.contentChanges.some(change => change.text.includes('<<<<<<<') || change.text.includes('>>>>>>>'))) {
                    analyzeConflicts(e.document);
                }
            }
        })
    );

    // Initial analysis
    if (vscode.window.activeTextEditor) {
        analyzeConflicts(vscode.window.activeTextEditor.document);
    }
    checkBackendHealth();

    // Register commands
    registerCommands(context);
}

function registerCommands(context: vscode.ExtensionContext) {
    context.subscriptions.push(
        vscode.commands.registerCommand('mergemind.resolveAllSafe', () => {
            vscode.window.showInformationMessage('MergeMinD: Resolving all safe conflicts...');
        }),
        vscode.commands.registerCommand('mergemind.applyResolution', (conflict: ClassifiedConflict) => {
            vscode.window.showInformationMessage(`Applying resolution for ${conflict.conflict_class}`);
            // Phase 24
        }),
        vscode.commands.registerCommand('mergemind.reviewConflict', (conflict: ClassifiedConflict) => {
            vscode.window.showInformationMessage(`Reviewing structural conflict in line ${conflict.block.start_line}`);
            // Phase 24
        }),
        vscode.commands.registerCommand('mergemind.goToConflict', (conflict: ClassifiedConflict) => {
            const editor = vscode.window.activeTextEditor;
            if (editor) {
                const line = Math.max(0, conflict.block.start_line - 1);
                const range = new vscode.Range(line, 0, line, 0);
                editor.selection = new vscode.Selection(range.start, range.end);
                editor.revealRange(range, vscode.TextEditorRevealType.InCenter);
            }
        })
    );
}

async function analyzeConflicts(document: vscode.TextDocument) {
    if (document.languageId !== 'python') { 
        statusBarItem.hide();
        return; 
    }
    
    const content = document.getText();
    if (!content.includes('<<<<<<<')) {
        lensProvider.updateConflicts(document.uri, []);
        panelProvider.refresh([]);
        statusBarItem.hide();
        return;
    }

    try {
        const conflicts = await backendClient.resolveFull({
            file_content: content,
            file_path: document.fileName
        });
        lensProvider.updateConflicts(document.uri, conflicts);
        panelProvider.refresh(conflicts);
        updateStatusBarCounts(conflicts);
    } catch (error) {
        console.error('Error analyzing conflicts:', error);
    }
}

async function checkBackendHealth() {
    const isHealthy = await backendClient.checkHealth();
    if (!isHealthy) {
        const selection = await vscode.window.showWarningMessage(
            'MergeMinD: Backend service is not running.',
            'Retry'
        );
        if (selection === 'Retry') { checkBackendHealth(); }
    }
}

function updateStatusBarCounts(conflicts: ClassifiedConflict[]) {
    const safe = conflicts.filter(c => c.resolution && c.conflict_class !== 'STRUCTURAL' && c.conflict_class !== 'UNKNOWN').length;
    const risky = conflicts.length - safe;
    
    if (conflicts.length > 0) {
        statusBarItem.text = `$(git-merge) MergeMinD: ⚡${safe} ⚠${risky}`;
        statusBarItem.show();
    } else {
        statusBarItem.hide();
    }
}

export function deactivate() {}
