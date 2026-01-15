import * as vscode from 'vscode';
import { ClassifiedConflict, ConflictClass } from '../models/types';

export class ConflictLensProvider implements vscode.CodeLensProvider {
    private _onDidChangeCodeLenses: vscode.EventEmitter<void> = new vscode.EventEmitter<void>();
    public readonly onDidChangeCodeLenses: vscode.Event<void> = this._onDidChangeCodeLenses.event;

    private conflicts: Map<string, ClassifiedConflict[]> = new Map();

    public updateConflicts(uri: vscode.Uri, conflicts: ClassifiedConflict[]) {
        this.conflicts.set(uri.toString(), conflicts);
        this._onDidChangeCodeLenses.fire();
    }

    public provideCodeLenses(document: vscode.TextDocument, token: vscode.CancellationToken): vscode.CodeLens[] {
        const lenses: vscode.CodeLens[] = [];
        const fileConflicts = this.conflicts.get(document.uri.toString());

        if (fileConflicts) {
            for (const conflict of fileConflicts) {
                // start_line is 1-indexed from backend
                const line = Math.max(0, conflict.block.start_line - 1);
                const range = new vscode.Range(line, 0, line, 0);
                
                const isSafe = conflict.resolution && 
                               conflict.conflict_class !== ConflictClass.STRUCTURAL && 
                               conflict.conflict_class !== ConflictClass.UNKNOWN;

                if (isSafe) {
                    lenses.push(new vscode.CodeLens(range, {
                        title: `⚡ MergeMinD: Apply Safe Resolution (${conflict.conflict_class})`,
                        command: "mergemind.applyResolution",
                        arguments: [conflict]
                    }));
                } else {
                    lenses.push(new vscode.CodeLens(range, {
                        title: `⚠ MergeMinD: Review Structural Conflict`,
                        command: "mergemind.reviewConflict",
                        arguments: [conflict]
                    }));
                }
            }
        }
        return lenses;
    }
}
