"use client"

import { useState, useEffect } from 'react'
import { AgentGuild } from '@/components/agent-guild'
import { AgentModal } from '@/components/agent-modal'
import { CreateAgentModal } from '@/components/create-agent-modal'
import { Agent } from '@/lib/types'

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([])
  const [selectedAgents, setSelectedAgents] = useState<Agent[]>([])
  const [isCreateModalOpen, setCreateModalOpen] = useState(false)
  const [isEditModalOpen, setEditModalOpen] = useState(false)
  const [editingAgent, setEditingAgent] = useState<Agent | null>(null)

  useEffect(() => {
    // Fetch agents from your API
    const fetchAgents = async () => {
      try {
        const response = await fetch('/api/v1/agents')
        const data = await response.json()
        setAgents(data)
      } catch (error) {
        console.error('Failed to fetch agents:', error)
      }
    }

    fetchAgents()
  }, [])

  const handleAddAgent = (agent: Agent) => {
    setSelectedAgents((prev) => [...prev, agent])
  }

  const handleCreateAgent = () => {
    setCreateModalOpen(true)
  }

  const handleEditAgent = (agent: Agent) => {
    setEditingAgent(agent)
    setEditModalOpen(true)
  }

  const handleSaveAgent = (agentData: any) => {
    // Logic to save new or updated agent
    console.log('Saving agent:', agentData)
    // Here you would typically make an API call to your backend
    // For now, we'll just close the modals
    setCreateModalOpen(false)
    setEditModalOpen(false)
  }

  return (
    <div className="h-full flex flex-col">
      <AgentGuild
        agents={agents}
        selectedAgents={selectedAgents}
        onAddAgent={handleAddAgent}
        onCreateAgent={handleCreateAgent}
        onEditAgent={handleEditAgent}
      />
      {isCreateModalOpen && (
        <CreateAgentModal
          isOpen={isCreateModalOpen}
          onClose={() => setCreateModalOpen(false)}
          onSave={handleSaveAgent}
        />
      )}
      {editingAgent && isEditModalOpen && (
        <AgentModal
          agent={editingAgent}
          isOpen={isEditModalOpen}
          onClose={() => setEditModalOpen(false)}
          onEdit={handleSaveAgent}
          onAdd={() => handleAddAgent(editingAgent)}
          isAdded={selectedAgents.some((a) => a.id === editingAgent.id)}
        />
      )}
      <div className="flex-1 bg-gray-900 p-4">
        <h2 className="text-white text-lg">Selected Agents</h2>
        {/* Display selected agents or other content here */}
      </div>
    </div>
  )
}
