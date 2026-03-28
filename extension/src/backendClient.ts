import axios, { AxiosInstance } from 'axios';
import * as vscode from 'vscode';
import { 
    ConflictBlock, 
    ClassifiedConflict, 
    AIResolutionRequest, 
    AIResolutionResponse, 
    ParseRequest 
} from './models/types';

export class BackendClient {
    private client: AxiosInstance;

    constructor(private port: number = 7878) {
        this.client = axios.create({
            baseURL: `http://127.0.0.1:${port}`,
            timeout: 30000 // 30 seconds for AI calls
        });
    }

    async checkHealth(): Promise<boolean> {
        try {
            const response = await this.client.get('/health');
            return response.status === 200;
        } catch (error) {
            return false;
        }
    }

    async resolveFull(request: ParseRequest): Promise<ClassifiedConflict[]> {
        const response = await this.client.post<ClassifiedConflict[]>('/resolve/full', request);
        return response.data;
    }

    async resolveAI(request: AIResolutionRequest): Promise<AIResolutionResponse> {
        const response = await this.client.post<AIResolutionResponse>('/resolve/ai', request);
        return response.data;
    }

    updatePort(port: number) {
        this.port = port;
        this.client.defaults.baseURL = `http://127.0.0.1:${port}`;
    }
}
