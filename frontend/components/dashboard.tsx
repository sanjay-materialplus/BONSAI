"use client"

import { useState, useEffect } from "react"
import { Header } from "./header"
import { AgentGuild } from "./agent-guild"
import { SessionSidebar } from "./session-sidebar"
import { FileUploadSidebar } from "./file-upload-sidebar"
import { ChatArea } from "./chat-area"
import { AgentSidebar } from "./agent-sidebar"
import { AgentModal } from "./agent-modal"
import { CreateAgentModal } from "./create-agent-modal"
import { SlideMenu } from "./slide-menu"
import { VectorDatabasePanel } from "./vector-database-panel"
import { DatabasePanel } from "./database-panel"
import { CrmPanel } from "./crm-panel"
import { sendToN8nWebhook } from "@/lib/api"

// ============================================================================
// lib/api.ts - API Client for FastAPI Backend
// ============================================================================

const API_BASE_URL = "http://localhost:8000/api/v1";

// --- TYPE DEFINITIONS ---
export interface MCPServer { id: string; name: string; url: string; description: string; capabilities: string[]; }
export interface Agent { id: string; name: string; description: string; avatar: string; tags: string[]; model_name: string; specialty: string; task: string; apiAccess: string[]; mcpServers: MCPServer[]; isActive: boolean; isCustom: boolean; createdBy?: string; connected_db?: string; table_name?: string; }
export interface Message { id: string; content: string; sender: 'user' | 'agent'; agentId?: string; timestamp: string; attachedFiles?: string[]; }
export interface UploadedFile { id: string; name: string; size: string; size_bytes: number; type: string; mime_type: string; uploadedAt: Date; }
export interface Session { id: string; user_id: string; name: string; last_active: string; messages?: Message[]; agents?: Agent[]; files?: UploadedFile[]; }
export interface MartechResponseItem {
  type: 'text' | 'image';
  content: string;
  format?: 'base64';
}


// --- API FUNCTIONS ---
async function apiFetch(url: string, options: RequestInit = {}) {
    const response = await fetch(url, {
        ...options,
        headers: {
            'Content-Type': 'application/json',
            ...options.headers,
        },
    });
    if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: 'An unknown API error occurred' }));
        throw new Error(errorData.detail || 'API request failed');
    }
    if (response.status === 204) return null;
    return response.json();
}

export const fetchAgents = (): Promise<Agent[]> => apiFetch(`${API_BASE_URL}/agents`);
export const createAgent = (agentData: Omit<Agent, 'isActive' | 'createdBy'>): Promise<Agent> => apiFetch(`${API_BASE_URL}/agents`, {
    method: 'POST',
    body: JSON.stringify(agentData),
});
export const updateAgent = (agentId: string, agentData: Partial<Agent>): Promise<Agent> => apiFetch(`${API_BASE_URL}/agents/${agentId}`, {
    method: 'PUT',
    body: JSON.stringify(agentData),
});
export const fetchSessions = (): Promise<Session[]> => apiFetch(`${API_BASE_URL}/sessions`);
export const createSession = (name: string): Promise<Session> => apiFetch(`${API_BASE_URL}/sessions`, {
    method: 'POST',
    body: JSON.stringify({ name }),
});
export const fetchSessionDetails = (sessionId: string): Promise<Session> => apiFetch(`${API_BASE_URL}/sessions/${sessionId}`);
export const sendMessage = (sessionId: string, content: string, attachedFiles?: string[], agentIds?: string[]): Promise<Message> => apiFetch(`${API_BASE_URL}/sessions/${sessionId}/messages`, {
    method: 'POST',
    body: JSON.stringify({ content, sender_type: 'user', attached_files: attachedFiles, agent_ids: agentIds }),
});
export const fetchFiles = async (): Promise<UploadedFile[]> => {
    const filesFromApi = await apiFetch(`${API_BASE_URL}/files`);
    return filesFromApi.map((file: any) => ({
        ...file,
        size: (file.size_bytes / 1024).toFixed(2) + ' KB',
        type: file.mime_type.split('/')[0] || 'file',
        uploadedAt: new Date(file.uploaded_at),
    }));
};
export const uploadFiles = async (files: FileList): Promise<UploadedFile[]> => {
    const formData = new FormData();
    Array.from(files).forEach(file => { formData.append('files', file) });
    const response = await fetch(`${API_BASE_URL}/files/upload`, { method: 'POST', body: formData });
    if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: 'File upload failed' }));
        throw new Error(errorData.detail);
    }
    const uploaded = await response.json();
    return uploaded.map((file: any) => ({
        ...file,
        size: (file.size_bytes / 1024).toFixed(2) + ' KB',
        type: file.mime_type.split('/')[0] || 'file',
        uploadedAt: new Date(file.uploaded_at),
    }));
};

// SQL Agent & CSV Upload
export const sqlQuery = async (sessionId: string, query: string): Promise<{ natural_language_response: string }> => 
    apiFetch(`${API_BASE_URL}/agents/sql-query`, {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId, query }),
    });

// Enhanced uploadCsv function with comprehensive debugging
export const uploadCsv = async (tableName: string, file: File): Promise<any> => {
    const formData = new FormData();
    formData.append('table_name', tableName);
    formData.append('file', file);
    
    // We know the correct URL now, so we can call it directly.
    const url = `${API_BASE_URL}/integrations/sql/upload-csv`;

    const response = await fetch(url, { 
        method: 'POST', 
        body: formData 
    });

    const result = await response.json();

    if (!response.ok) {
        // If the server returns an error, throw an error with the message
        throw new Error(result.detail || `HTTP error! status: ${response.status}`);
    }

    // If the response is successful, return the JSON data
    return result;
};

// Also add this helper function to test the API connection
export const testApiConnection = async (): Promise<boolean> => {
    try {
        console.log("Testing API connection to:", API_BASE_URL);
        const response = await fetch(`${API_BASE_URL}/health`);
        console.log("Health check response:", {
            status: response.status,
            ok: response.ok
        });
        return response.ok;
    } catch (error) {
        console.error("API connection test failed:", error);
        return false;
    }
};

export const martechQuery = async (sessionId: string, query: string): Promise<{ result: MartechResponseItem[] }> => 
    apiFetch(`${API_BASE_URL}/agents/martech-query`, {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId, query: query }),
    });

// ============================================================================
// components/dashboard.tsx - The Main Dashboard Component
// ============================================================================

export function Dashboard() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [selectedAgents, setSelectedAgents] = useState<Agent[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);
  const [currentSession, setCurrentSession] = useState<Session | null>(null);
  const [allSessions, setAllSessions] = useState<Session[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isStreaming, setIsStreaming] = useState(false);
  const [isSideMenuOpen, setIsSideMenuOpen] = useState(false);
  const [selectedAgentForModal, setSelectedAgentForModal] = useState<Agent | null>(null);
  const [isCreateAgentModalOpen, setIsCreateAgentModalOpen] = useState(false);
  const [currentPage, setCurrentPage] = useState<string>("dashboard");
  const [showWebsiteIndexerPanel, setShowWebsiteIndexerPanel] = useState(false);
  const [isIndexingComplete, setIsIndexingComplete] = useState(false);
  
  // Check if website indexer agent is selected
  const isWebsiteIndexerSelected = selectedAgents.some(agent => agent.id === "website_indexer");
  const handleNewSession = async () => {
    console.log("Creating a new session from sidebar.");
    setIsLoading(true);
    setMessages([]);
    setSelectedAgents([]);
    try {
      const newSession = await createSession(`Session ${new Date().toLocaleTimeString()}`);
      setCurrentSession(newSession);
      setAllSessions(prev => [newSession, ...prev]);
    } catch (error) {
      console.error("Failed to create new session:", error);
    } finally {
      setIsLoading(false);
    }
  };
  useEffect(() => {
    const initializeApp = async () => {
      setIsLoading(true);
      try {
        const [allAgents, userFiles, sessions] = await Promise.all([
            fetchAgents(),
            fetchFiles(),
            fetchSessions()
        ]);
        
        setAgents(allAgents);
        setUploadedFiles(userFiles);
        setAllSessions(sessions);

        if (sessions && sessions.length > 0) {
          const sessionDetails = await fetchSessionDetails(sessions[0].id);
          setCurrentSession(sessionDetails);
          setMessages(sessionDetails.messages || []);
        } else {
          const newSession = await createSession(`Session ${new Date().toLocaleDateString()}`);
          setCurrentSession(newSession);
          setMessages([]);
        }
      } catch (error) {
        console.error("Initialization failed:", error);
      } finally {
        setIsLoading(false);
      }
    };
    initializeApp();
  }, []);

  // **STEP 3: ADD THE LOGIC TO CREATE A NEW SESSION**
  useEffect(() => {
    // Don't run this on initial load or if there's no active session
    if (isLoading || !currentSession) return;

    // Run only when the website indexer agent is added
    if (isWebsiteIndexerSelected && !showWebsiteIndexerPanel) {
      setShowWebsiteIndexerPanel(true);
    }
    
    // Run only when the last agent is removed
    if (!isWebsiteIndexerSelected && selectedAgents.length === 0 && messages.length > 0) {
      const createNewSession = async () => {
        console.log("Last agent removed, creating new session.");
        
        // Clear UI state
        setMessages([]);
        setIsStreaming(false);

        // Create the new session and make it active
        const newSession = await createSession(`Session ${new Date().toLocaleTimeString()}`);
        setCurrentSession(newSession);
        
        // Add the new session to the top of the list for the UI
        setAllSessions(prev => [newSession, ...prev]);
      };
      
      createNewSession();
    }
  }, [selectedAgents.length, messages.length, currentSession, isWebsiteIndexerSelected]); // Updated dependency array to ensure proper triggering
  
  const checkIndexingStatus = async (indexName: string) => {
    try {
      const response = await fetch('http://localhost:8000/api/v1/index-status', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ index_name: indexName }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: 'Failed to check index status' }));
        throw new Error(errorData.detail || 'Failed to check index status');
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Error checking indexing status:', error);
      return null;
    }
  };
  
  const handleAddAgent = (agentToAdd: Agent) => {
    if (!selectedAgents.find(a => a.id === agentToAdd.id)) {
      setSelectedAgents(prev => [...prev, { ...agentToAdd, isActive: true }]);
    }
  };

  const handleRemoveAgent = (agentId: string) => {
    setSelectedAgents(prev => prev.filter(agent => agent.id !== agentId));
  };

  const handleFileUpload = async (files: FileList | null) => {
      if (!files) return;
      try {
          const newFiles = await uploadFiles(files);
          setUploadedFiles(prev => [...prev, ...newFiles]);
      } catch (error) {
          console.error("File upload failed:", error);
      }
  };

  // **STEP 4: REINSTATE THE SESSION SELECTION HANDLER**
  const handleSelectSession = async (sessionId: string) => {
    if (currentSession?.id === sessionId) return; // Avoid reloading the same session

    setIsLoading(true);
    try {
      const sessionDetails = await fetchSessionDetails(sessionId);
      setCurrentSession(sessionDetails);
      setMessages(sessionDetails.messages || []);
      setSelectedAgents(sessionDetails.agents || []);
    } catch (error) {
      console.error("Failed to switch session:", error);
    } finally {
      setIsLoading(false);
    }
  };


  // const handleSendMessage = async (content: string, attachedFiles?: string[]) => {
  //   if (!currentSession) return;
  const handleSendMessage = async (content: string, attachedFiles?: string[], agentIds?: string[]) => {
    if (!currentSession) return;

    const userMessage: Message = { id: `temp-${Date.now()}`, content, sender: "user", timestamp: new Date().toISOString(), attachedFiles };
    setMessages(prev => [...prev, userMessage]);
    setIsStreaming(true);
    try {
      const targetAgentIds = agentIds || selectedAgents.map(a => a.id);

      if (targetAgentIds.includes('martech_agent')) {
        const response = await martechQuery(currentSession.id, content);
        const newMessages: Message[] = response.result.map((item, index) => ({
          id:        `agent-${Date.now()}-${index}-${Math.random().toString(36).substring(2, 9)}`,
          content:   item.type === 'image'
                      ? `data:image/png;base64,${item.content}`
                      : item.content,
          type:      item.type,
          sender:    'agent',
          agentId:   'martech_agent',
          timestamp: new Date().toISOString(),
        }));
        setMessages(prev => [...prev, ...newMessages]);
      } else if (targetAgentIds.includes('sql')) {
        const response = await sqlQuery(currentSession.id, content);
        const agentResponse: Message = {
          id: `agent-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`,
          content: response.natural_language_response,
          sender: 'agent',
          agentId: 'sql',
          timestamp: new Date().toISOString(),
        };
        setMessages(prev => [...prev, agentResponse]);
      } else {
        const response = await sendMessage(currentSession.id, content, attachedFiles, targetAgentIds);
        const agentResponse: Message = {
          id: `agent-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`,
          content: response.content,
          sender: 'agent',
          agentId: response.agentId,
          timestamp: new Date().toISOString(),
        };
        setMessages(prev => [...prev, agentResponse]);
      }
    } catch (error) {
      console.error("Failed to process message:", error);
      const errorResponse: Message = { id: `err-${Date.now()}`, content: `Error: ${error instanceof Error ? error.message : 'Unknown error'}`, sender: 'agent', agentId: 'system', timestamp: new Date().toISOString() };
      setMessages(prev => [...prev, errorResponse]);
    } finally {
      setIsStreaming(false);
    }
  };

  const handleCreateAgent = async (agentData: any) => {
    try {
      const newAgent = await createAgent(agentData);
      setAgents(prev => [...prev, newAgent]);
      setIsCreateAgentModalOpen(false);
    } catch (error) {
      console.error("Failed to create agent:", error);
    }
  };

  const handleEditAgent = async (updatedAgentData: Agent) => {
    try {
      const updatedAgent = await updateAgent(updatedAgentData.id, updatedAgentData);
      setAgents(prev => prev.map(agent => agent.id === updatedAgent.id ? updatedAgent : agent));
      setSelectedAgents(prev => prev.map(agent => agent.id === updatedAgent.id ? updatedAgent : agent));
      setSelectedAgentForModal(null);
    } catch (error) {
      console.error("Failed to edit agent:", error);
    }
  };

  if (isLoading) {
    return (
      <div className="h-screen bg-gray-900 text-white flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-pink-500 mx-auto mb-4"></div>
          <p>Loading M+ BonsAI...</p>
        </div>
      </div>
    );
  }

  if (currentPage === "vector") return <VectorDatabasePanel onBack={() => setCurrentPage("dashboard")} />;
  if (currentPage === "database") return <DatabasePanel onBack={() => setCurrentPage("dashboard")} onUploadCsv={uploadCsv} />;
  if (currentPage === "crm") return <CrmPanel onBack={() => setCurrentPage("dashboard")} />;

  return (
    <div className="h-screen bg-gray-900 text-white flex flex-col overflow-hidden">
      {/* The Header component now takes three props */}
      <Header
        onMenuToggle={() => setIsSideMenuOpen(true)}
        onNewSession={handleNewSession}
        currentSession={currentSession}
      />
      
      {/* The session props are correctly passed to the SlideMenu */}
      <SlideMenu 
        isOpen={isSideMenuOpen} 
        onClose={() => setIsSideMenuOpen(false)} 
        onNavigate={(page) => { setCurrentPage(page); setIsSideMenuOpen(false); }}
        sessions={allSessions}
        currentSessionId={currentSession?.id}
        onSelectSession={handleSelectSession}
      />

      <AgentGuild onAddAgent={handleAddAgent} selectedAgents={selectedAgents} onCreateAgent={() => setIsCreateAgentModalOpen(true)} onEditAgent={setSelectedAgentForModal} agents={agents} />
      
      <div className="flex flex-1 min-h-0">
        <FileUploadSidebar uploadedFiles={uploadedFiles} onFileUpload={handleFileUpload} />
        <ChatArea 
          messages={messages} 
          onSendMessage={handleSendMessage} 
          selectedAgents={selectedAgents} 
          isStreaming={isStreaming} 
          uploadedFiles={uploadedFiles} 
          agents={agents}
          onAgentUpdate={(agentId, updates) => {
            // Update the selected agents with the new properties
            setSelectedAgents(prev => prev.map(agent => 
              agent.id === agentId ? { ...agent, ...updates } : agent
            ));
          }}
          showWebsiteIndexerPanel={showWebsiteIndexerPanel}
          onWebsiteIndexerClose={() => {
            // Close the website indexer panel
            setShowWebsiteIndexerPanel(false);
          }}
          checkIndexingStatus={async (indexName: string) => {
            try {
              const response = await fetch('http://localhost:8000/api/v1/index-status', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ index_name: indexName }),
              });

              if (!response.ok) {
                const errorData = await response.json().catch(() => ({ detail: 'Failed to check index status' }));
                throw new Error(errorData.detail || 'Failed to check index status');
              }

              const data = await response.json();
              return data;
            } catch (error) {
              console.error('Error checking indexing status:', error);
              return null;
            }
          }}
          isIndexingComplete={isIndexingComplete}
          onIndexingComplete={() => setIsIndexingComplete(true)}
        />
        <AgentSidebar selectedAgents={selectedAgents} onRemoveAgent={handleRemoveAgent} />
      </div>
      {selectedAgentForModal && (
        <AgentModal agent={selectedAgentForModal} isOpen={!!selectedAgentForModal} onClose={() => setSelectedAgentForModal(null)} onEdit={handleEditAgent} onAdd={() => handleAddAgent(selectedAgentForModal)} isAdded={selectedAgents.some((a) => a.id === selectedAgentForModal.id)} />
      )}
      {isCreateAgentModalOpen && (
        <CreateAgentModal isOpen={isCreateAgentModalOpen} onClose={() => setIsCreateAgentModalOpen(false)} onSave={handleCreateAgent} />
      )}
    </div>
  );
}
