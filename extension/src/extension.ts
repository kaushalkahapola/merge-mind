import * as vscode from 'vscode';
import * as path from 'path';
import * as os from 'os';
import { spawn, ChildProcess } from 'child_process';
import { BackendClient } from './backendClient';
import { AIClient } from './aiClient';
import { ConflictLensProvider } from './ui/conflictLens';
import { ConflictPanelProvider } from './ui/conflictPanel';
import { ClassifiedConflict } from './models/types';

let backendClient: BackendClient;
let statusBarItem: vscode.StatusBarItem;
let lensProvider: ConflictLensProvider;
let panelProvider: ConflictPanelProvider;
let bundledBackendProcess: ChildProcess | null = null;

export function activate(context: vscode.ExtensionContext) {
    const config = vscode.workspace.getConfiguration('mergemind');
    const port = config.get<number>('backendPort', 7878);
    
    // Start bundled backend if available
    startBundledBackend(context, port);
    
    backendClient = new BackendClient(port);

    lensProvider = new ConflictLensProvider();
    panelProvider = new ConflictPanelProvider();
    statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    statusBarItem.command = 'mergemind.conflictView.focus';

    context.subscriptions.push(
        vscode.languages.registerCodeLensProvider({ language: 'python' }, lensProvider),
        vscode.window.registerTreeDataProvider('mergemind.conflictView', panelProvider)
    );

    context.subscriptions.push(
        statusBarItem,
        vscode.window.onDidChangeActiveTextEditor(editor => {
            if (editor) { analyzeConflicts(editor.document); }
        }),
        vscode.workspace.onDidSaveTextDocument(doc => analyzeConflicts(doc)),
        vscode.workspace.onDidChangeTextDocument(e => {
            if (vscode.window.activeTextEditor && e.document === vscode.window.activeTextEditor.document) {
                if (e.contentChanges.some(change => change.text.includes('<<<<<<<'))) {
                    analyzeConflicts(e.document);
                }
            }
        })
    );

    if (vscode.window.activeTextEditor) {
        analyzeConflicts(vscode.window.activeTextEditor.document);
    }
    checkBackendHealth();
    registerCommands(context);
}

function registerCommands(context: vscode.ExtensionContext) {
    context.subscriptions.push(
        vscode.commands.registerCommand('mergemind.goToConflict', (conflict: ClassifiedConflict) => {
            const editor = vscode.window.activeTextEditor;
            if (editor) {
                const range = new vscode.Range(conflict.block.start_line - 1, 0, conflict.block.end_line - 1, 0);
                editor.selection = new vscode.Selection(range.start, range.end);
                editor.revealRange(range, vscode.TextEditorRevealType.InCenter);
            }
        }),
        
        vscode.commands.registerCommand('mergemind.applyResolution', async (conflict: ClassifiedConflict) => {
            if (!conflict.resolution) { return; }
            const editor = vscode.window.activeTextEditor;
            if (!editor) { return; }

            const success = await applyTextReplacement(
                editor.document.uri,
                conflict.block.start_line - 1,
                conflict.block.end_line,
                conflict.resolution
            );

            if (success) {
                vscode.window.showInformationMessage(`Applied ${conflict.conflict_class} resolution.`);
                analyzeConflicts(editor.document);
            }
        }),

        vscode.commands.registerCommand('mergemind.reviewConflict', async (conflict: ClassifiedConflict) => {
            showAIReviewPanel(context, conflict);
        }),

        vscode.commands.registerCommand('mergemind.resolveAllSafe', async () => {
            const editor = vscode.window.activeTextEditor;
            if (!editor) { return; }
            
            const content = editor.document.getText();
            try {
                const conflicts = await backendClient.resolveFull({
                    file_content: content,
                    file_path: editor.document.fileName
                });
                
                const safeConflicts = conflicts.filter(c => 
                    c.resolution && 
                    c.conflict_class !== 'STRUCTURAL' && 
                    c.conflict_class !== 'UNKNOWN'
                );

                if (safeConflicts.length === 0) {
                    vscode.window.showInformationMessage("No safe conflicts found to resolve.");
                    return;
                }

                safeConflicts.sort((a, b) => b.block.start_line - a.block.start_line);
                
                const edit = new vscode.WorkspaceEdit();
                for (const c of safeConflicts) {
                    const range = new vscode.Range(c.block.start_line - 1, 0, c.block.end_line, 0);
                    edit.replace(editor.document.uri, range, c.resolution + '\n');
                }
                
                await vscode.workspace.applyEdit(edit);
                vscode.window.showInformationMessage(`Resolved ${safeConflicts.length} safe conflicts.`);
                analyzeConflicts(editor.document);
                
            } catch (error) {
                vscode.window.showErrorMessage(`Error in bulk resolve: ${error}`);
            }
        })
    );
}

async function applyTextReplacement(uri: vscode.Uri, startLine: number, endLine: number, newText: string): Promise<boolean> {
    const edit = new vscode.WorkspaceEdit();
    const range = new vscode.Range(startLine, 0, endLine, 0);
    edit.replace(uri, range, newText + '\n');
    return vscode.workspace.applyEdit(edit);
}

async function showAIReviewPanel(context: vscode.ExtensionContext, conflict: ClassifiedConflict) {
    const panel = vscode.window.createWebviewPanel(
        'mergemindReview',
        `Review Conflict: Line ${conflict.block.start_line}`,
        vscode.ViewColumn.Two,
        { enableScripts: true }
    );

    panel.webview.html = `<html><body><h3>Resolving with AI...</h3></body></html>`;

    try {
        const config = vscode.workspace.getConfiguration('mergemind');
        const apiKey = config.get<string>('apiKey', '');
        
        if (!apiKey) {
            panel.webview.html = `<html><body><h3 style="color:red">Error</h3><p>API Key missing. Please set it in VS Code settings.</p></body></html>`;
            return;
        }

        // Initialize AI Client directly in extension
        const aiClient = new AIClient(apiKey, config.get<string>('baseUrl'));
        
        const editor = vscode.window.activeTextEditor;
        const fileContext = editor ? editor.document.getText() : ""; 

        const aiResponse = await aiClient.resolveConflict(
            conflict, 
            fileContext, 
            config.get<string>('model', 'gpt-4o')
        );

        panel.webview.html = getReviewHtml(conflict, aiResponse);

        panel.webview.onDidReceiveMessage(async message => {
            if (message.command === 'accept') {
                const editor = vscode.window.activeTextEditor;
                if (editor) {
                    await applyTextReplacement(editor.document.uri, conflict.block.start_line - 1, conflict.block.end_line, message.text);
                    panel.dispose();
                    analyzeConflicts(editor.document);
                }
            } else if (message.command === 'reject') {
                panel.dispose();
            }
        });

    } catch (error) {
        panel.webview.html = `<html><body><h3 style="color:red">Error</h3><p>AI call failed: ${error}</p></body></html>`;
    }
}

function getReviewHtml(conflict: ClassifiedConflict, ai: any) {
    return `
    <html>
    <head>
        <style>
            body { font-family: sans-serif; padding: 20px; line-height: 1.6; }
            pre { background: #1e1e1e; color: #d4d4d4; padding: 15px; border-radius: 5px; overflow-x: auto; }
            .actions { margin-top: 20px; display: flex; gap: 10px; }
            button { padding: 10px 20px; cursor: pointer; border: none; border-radius: 3px; font-weight: bold; }
            .btn-accept { background: #28a745; color: white; }
            .btn-reject { background: #dc3545; color: white; }
            .explanation { font-style: italic; color: #6a737d; margin-top: 10px; }
        </style>
    </head>
    <body>
        <h2>AI Proposed Resolution</h2>
        <p><strong>Reason:</strong> ${conflict.reason}</p>
        
        <div class="explanation">
            <strong>AI Explanation:</strong> ${ai.explanation}
        </div>

        <pre><code>${ai.resolution}</code></pre>

        <div class="actions">
            <button class="btn-accept" onclick="accept()">Accept Resolution</button>
            <button class="btn-reject" onclick="reject()">Reject</button>
        </div>

        <script>
            const vscode = acquireVsCodeApi();
            function accept() {
                vscode.postMessage({ command: 'accept', text: \`${ai.resolution.replace(/`/g, '\\`').replace(/\$/g, '\\$')}\` });
            }
            function reject() {
                vscode.postMessage({ command: 'reject' });
            }
        </script>
    </body>
    </html>`;
}

async function analyzeConflicts(document: vscode.TextDocument) {
    if (document.languageId !== 'python') { return; }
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
        const selection = await vscode.window.showWarningMessage('MergeMinD: Backend service is not running.', 'Retry');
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

export function deactivate() {
    if (bundledBackendProcess) {
        bundledBackendProcess.kill();
    }
}

function getExecutablePath(context: vscode.ExtensionContext): string {
    const platform = os.platform();
    let executableName: string;

    if (platform === 'win32') {
        executableName = 'mergemind-backend.exe';
    } else if (platform === 'darwin') {
        executableName = 'mergemind-backend-macos';
    } else {
        executableName = 'mergemind-backend-linux';
    }

    return path.join(context.extensionPath, 'bin', executableName);
}

async function startBundledBackend(context: vscode.ExtensionContext, port: number) {
    try {
        const execPath = getExecutablePath(context);
        const fs = require('fs');
        
        if (!fs.existsSync(execPath)) {
            // Bundled executable not found - user will need local backend or manual setup
            console.log('MergeMinD: Bundled backend executable not found. Using local backend on port ' + port);
            return;
        }

        // Check if something is already running on the port
        const healthCheck = new BackendClient(port);
        const isHealthy = await healthCheck.checkHealth();
        
        if (isHealthy) {
            console.log('MergeMinD: Backend already running on port ' + port);
            return;
        }

        // Start the bundled executable
        const child = spawn(execPath, ['--port', port.toString()], {
            detached: false,
            stdio: 'ignore'
        });
        bundledBackendProcess = child;

        child.on('error', (err) => {
            console.error('Failed to start bundled backend:', err);
            vscode.window.showWarningMessage('MergeMinD: Could not start backend service.');
        });

        // Give it a moment to start
        await new Promise(resolve => setTimeout(resolve, 2000));
        
        console.log('MergeMinD: Bundled backend started successfully');

    } catch (error) {
        console.error('Error starting bundled backend:', error);
    }
}
