"use client"

import { useState, useEffect } from "react"
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"

interface Agent {
  id: string
  name: string
  description: string
  avatar: string
  tags: string[]
  model_name: string
  specialty: string
  task: string
  apiAccess: string[]
  mcpServers: any[] // Adjust as per your MCPServer interface
  isActive: boolean
  isCustom: boolean
  createdBy?: string
  connected_db?: string
  table_name?: string
  pinecone_index?: string // New field for Pinecone index
}

interface EditAgentModalProps {
  isOpen: boolean
  onClose: () => void
  agent: Agent | null
  onSave: (updatedAgent: Agent) => void
}

export function EditAgentModal({ isOpen, onClose, agent, onSave }: EditAgentModalProps) {
  const [editedAgent, setEditedAgent] = useState<Agent | null>(agent)
  const [availableTables, setAvailableTables] = useState<string[]>([])
  const [availablePineconeIndexes, setAvailablePineconeIndexes] = useState<string[]>([])

  useEffect(() => {
    setEditedAgent(agent)
  }, [agent])

  useEffect(() => {
    if (isOpen) {
      // Fetch available tables from the backend
      const fetchTables = async () => {
        try {
          const response = await fetch("/api/v1/connections/tables/all");
          if (!response.ok) {
            // If the endpoint doesn't exist or returns an error, use an empty array
            setAvailableTables([]);
            return;
          }
          const tables = await response.json();
          setAvailableTables(tables);
        } catch (error) {
          console.error("Failed to fetch tables:", error);
          // If there's an error, use an empty array
          setAvailableTables([]);
        }
      };
      fetchTables();

      // Fetch available Pinecone indexes
      const fetchPineconeIndexes = async () => {
        try {
          const response = await fetch("http://localhost:8000/api/v1/pinecone-indexes");
          if (!response.ok) {
            setAvailablePineconeIndexes([]);
            return;
          }
          const indexes = await response.json();
          setAvailablePineconeIndexes(indexes);
        } catch (error) {
          console.error("Failed to fetch Pinecone indexes:", error);
          setAvailablePineconeIndexes([]);
        }
      };
      fetchPineconeIndexes();
    }
  }, [isOpen]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { id, value } = e.target
    setEditedAgent((prev) => (prev ? { ...prev, [id]: value } : null))
  }

  const handleSelectChange = (value: string, field: string) => {
    setEditedAgent((prev) => (prev ? { ...prev, [field]: value } : null))
  }

  const handleSave = () => {
    if (editedAgent) {
      onSave(editedAgent)
      onClose()
    }
  }

  if (!agent) return null

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-[425px] bg-gray-800 text-white border-gray-700">
        <DialogHeader>
          <DialogTitle className="text-white">Edit Agent: {agent.name}</DialogTitle>
        </DialogHeader>
        <div className="grid gap-4 py-4">
          <div className="grid grid-cols-4 items-center gap-4">
            <Label htmlFor="name" className="text-right text-gray-300">
              Name
            </Label>
            <Input id="name" value={editedAgent?.name || ""} onChange={handleChange} className="col-span-3 bg-gray-700 border-gray-600 text-white" />
          </div>
          <div className="grid grid-cols-4 items-center gap-4">
            <Label htmlFor="description" className="text-right text-gray-300">
              Description
            </Label>
            <Input id="description" value={editedAgent?.description || ""} onChange={handleChange} className="col-span-3 bg-gray-700 border-gray-600 text-white" />
          </div>
          {/* Add more fields as needed */}
          <div className="grid grid-cols-4 items-center gap-4">
            <Label htmlFor="connected_db" className="text-right text-gray-300">
              Connect to Table
            </Label>
            <Select onValueChange={(value) => handleSelectChange(value, "connected_db")} value={editedAgent?.connected_db || ""}>
              <SelectTrigger className="col-span-3 bg-gray-700 border-gray-600 text-white">
                <SelectValue placeholder="Select a table" />
              </SelectTrigger>
              <SelectContent className="bg-gray-700 text-white border-gray-600">
                {availableTables.map((table) => (
                  <SelectItem key={table} value={table}>
                    {table}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {agent.id === "website_indexer" && (
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="pinecone_index" className="text-right text-gray-300">
                Pinecone Index
              </Label>
              <Select onValueChange={(value) => handleSelectChange(value, "pinecone_index")} value={editedAgent?.pinecone_index || ""}>
                <SelectTrigger className="col-span-3 bg-gray-700 border-gray-600 text-white">
                  <SelectValue placeholder="Select Pinecone Index" />
                </SelectTrigger>
                <SelectContent className="bg-gray-700 text-white border-gray-600">
                  {availablePineconeIndexes.map((index) => (
                    <SelectItem key={index} value={index}>
                      {index}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose} className="border-gray-600 text-gray-300 hover:bg-gray-700">
            Cancel
          </Button>
          <Button onClick={handleSave} className="bg-pink-600 hover:bg-pink-700 text-white">
            Save changes
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
