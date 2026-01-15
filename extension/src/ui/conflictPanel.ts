import * as vscode from 'vscode';
import { ClassifiedConflict, ConflictClass } from '../models/types';

export class ConflictPanelProvider implements vscode.TreeDataProvider<ConflictItem> {
    private _onDidChangeTreeData: vscode.EventEmitter<ConflictItem | undefined | void> = new vscode.EventEmitter<ConflictItem | undefined | void>();
    readonly onDidChangeTreeData: vscode.Event<ConflictItem | undefined | void> = this._onDidChangeTreeData.event;

    private conflicts: ClassifiedConflict[] = [];

    refresh(conflicts: ClassifiedConflict[]): void {
        this.conflicts = conflicts;
        this._onDidChangeTreeData.fire();
    }

    getTreeItem(element: ConflictItem): vscode.TreeItem {
        return element;
    }

    getChildren(element?: ConflictItem): Thenable<ConflictItem[]> {
        if (element) {
            return Promise.resolve([]);
        } else {
            return Promise.resolve(this.conflicts.map(c => new ConflictItem(c)));
        }
    }
}

class ConflictItem extends vscode.TreeItem {
    constructor(public readonly conflict: ClassifiedConflict) {
        const isSafe = conflict.resolution && 
                       conflict.conflict_class !== ConflictClass.STRUCTURAL && 
                       conflict.conflict_class !== ConflictClass.UNKNOWN;
        
        const label = `Line ${conflict.block.start_line}: ${conflict.conflict_class}`;
        super(label, vscode.TreeItemCollapsibleState.None);

        this.tooltip = conflict.reason;
        this.description = isSafe ? "⚡ Safe" : "⚠ Review";
        this.iconPath = new vscode.ThemeIcon(isSafe ? "check" : "warning", new vscode.ThemeColor(isSafe ? "charts.green" : "charts.amber"));
        
        this.command = {
            command: 'mergemind.goToConflict',
            title: 'Go to Conflict',
            arguments: [conflict]
        };
    }
}
