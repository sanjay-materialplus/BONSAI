"use client"

import { PlusCircle, MessageSquare } from "lucide-react"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"

interface Session {
  id: string;
  name: string;
  last_active: string;
}

interface SessionSidebarProps {
  sessions: Session[];
  currentSessionId?: string;
  onSelectSession: (sessionId: string) => void;
  onNewSession: () => void;
}

export function SessionSidebar({ sessions, currentSessionId, onSelectSession, onNewSession }: SessionSidebarProps) {
  
  const formatTimeAgo = (dateString: string) => {
    const date = new Date(dateString);
    if (isNaN(date.getTime())) return "Invalid date";
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.round(diffMs / (1000 * 60));
    if (diffMins < 60) return `${diffMins}m ago`;
    const diffHours = Math.round(diffMins / 60);
    if (diffHours < 24) return `${diffHours}h ago`;
    const diffDays = Math.round(diffHours / 24);
    return `${diffDays}d ago`;
  };

  return (
    <div className="w-64 bg-gray-900 border-r border-gray-700 p-3 flex flex-col h-full">
      <div className="flex items-center justify-between mb-4 flex-shrink-0">
        <h3 className="text-sm font-semibold text-white">Chat History</h3>
        <Button variant="ghost" size="icon" className="text-gray-400 hover:text-white h-6 w-6" onClick={onNewSession}>
          <PlusCircle className="h-4 w-4" />
        </Button>
      </div>
      
      <div className="flex-1 overflow-y-auto space-y-1 pr-1 -mr-1">
        {sessions.map((session) => (
          <div
            key={session.id}
            onClick={() => onSelectSession(session.id)}
            className={cn(
              "p-2 rounded-lg cursor-pointer transition-colors group",
              currentSessionId === session.id
                ? "bg-pink-600/20 text-white"
                : "text-gray-400 hover:bg-gray-800 hover:text-white"
            )}
          >
            <div className="text-sm font-medium truncate mb-1">{session.name}</div>
            <div className="flex items-center space-x-2 text-xs opacity-70">
              <MessageSquare className="h-3 w-3" />
              <span>{formatTimeAgo(session.last_active)}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}