export enum ConflictClass {
    IDENTICAL = "IDENTICAL",
    WHITESPACE_ONLY = "WHITESPACE_ONLY",
    IMPORT_ADD = "IMPORT_ADD",
    COMMENT_ONLY = "COMMENT_ONLY",
    ADDITIVE = "ADDITIVE",
    STRUCTURAL = "STRUCTURAL",
    UNKNOWN = "UNKNOWN"
}

export interface ConflictBlock {
    index: number;
    start_line: number;
    end_line: number;
    ours_raw: string;
    theirs_raw: string;
    base_raw?: string;
    ours_ast_valid: boolean;
    theirs_ast_valid: boolean;
}

export interface ClassifiedConflict {
    block: ConflictBlock;
    conflict_class: ConflictClass;
    confidence: number;
    resolution?: string;
    reason: string;
}

export interface AIResolutionRequest {
    conflict: ClassifiedConflict;
    file_context: string;
    provider?: string;
    model: string;
    api_key: string;
    base_url?: string;
}

export interface AIResolutionResponse {
    resolution: string;
    explanation: string;
    confidence: number;
}

export interface ParseRequest {
    file_content: string;
    file_path?: string;
}
