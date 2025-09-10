// BonsAI/lib/api.ts
const API_BASE_URL = "http://localhost:8000/api/v1";

export const fetchAgents = async () => {
  const response = await fetch(`${API_BASE_URL}/agents`);
  if (!response.ok) {
    throw new Error("Failed to fetch agents");
  }
  return response.json();
};

export const createAgent = async (agentData: any) => {
  const response = await fetch(`${API_BASE_URL}/agents`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(agentData),
  });
  if (!response.ok) {
    throw new Error("Failed to create agent");
  }
  return response.json();
};

// Add other functions for sessions, messages, etc.
export const sendMessage = async (sessionId: string, content: string) => {
    const response = await fetch(`${API_BASE_URL}/sessions/${sessionId}/messages`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content, sender_type: 'user' }),
    });
    if (!response.ok) {
        throw new Error("Failed to send message");
    }
    return response.json();
}

export const sendToN8nWebhook = async (data: any) => {
  const webhookUrl = process.env.NEXT_PUBLIC_N8N_WEBHOOK_URL;
  if (!webhookUrl) {
    throw new Error("N8N_WEBHOOK_URL is not defined");
  }

  const response = await fetch(webhookUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    throw new Error("Failed to send data to n8n webhook");
  }

  return response.json();
};