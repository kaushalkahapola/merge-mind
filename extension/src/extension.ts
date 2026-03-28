import * as vscode from 'vscode';
import { BackendClient } from './backendClient';

let backendClient: BackendClient;
let statusBarItem: vscode.StatusBarItem;

export function activate(context: vscode.ExtensionContext) {
    console.log('MergeMinD extension is now active');

    const config = vscode.workspace.getConfiguration('semanticResolver');
    const port = config.get<number>('backendPort', 7878);
    backendClient = new BackendClient(port);

    // Create status bar item
    statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    statusBarItem.command = 'mergemind.showConflictPanel';
    context.subscriptions.push(statusBarItem);

    // Update status bar when active editor changes
    context.subscriptions.push(
        vscode.window.onDidChangeActiveTextEditor(updateStatusBarItem),
        vscode.workspace.onDidChangeTextDocument(updateStatusBarItem)
    );

    // Initial check
    updateStatusBarItem();
    checkBackendHealth();

    // Register commands
    let resolveAllSafe = vscode.commands.registerCommand('mergemind.resolveAllSafe', () => {
        vscode.window.showInformationMessage('MergeMinD: Resolving all safe conflicts...');
        // Logic will be added in Phase 25
    });

    let showConflictPanel = vscode.commands.registerCommand('mergemind.showConflictPanel', () => {
        vscode.window.showInformationMessage('MergeMinD: Opening Conflict Panel...');
        // Logic will be added in Phase 24
    });

    context.subscriptions.push(resolveAllSafe, showConflictPanel);
}

async function checkBackendHealth() {
    const isHealthy = await backendClient.checkHealth();
    if (!isHealthy) {
        vscode.window.showWarningMessage(
            'MergeMinD: Backend service is not running. Please start the local Python server.',
            'Retry'
        ).then(selection => {
            if (selection === 'Retry') {
                checkBackendHealth();
            }
        });
    } else {
        console.log('MergeMinD: Backend is healthy');
    }
}

function updateStatusBarItem(): void {
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.document.languageId !== 'python') {
        statusBarItem.hide();
        return;
    }

    const content = editor.document.getText();
    const hasConflicts = content.includes('<<<<<<<');
    
    if (hasConflicts) {
        statusBarItem.text = `$(git-merge) MergeMinD: Conflicts detected`;
        statusBarItem.color = new vscode.ThemeColor('statusBarItem.warningForeground');
        statusBarItem.show();
    } else {
        statusBarItem.hide();
    }
}

export function deactivate() {
    if (statusBarItem) {
        statusBarItem.dispose();
    }
}
