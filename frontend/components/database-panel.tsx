"use client"

import { useState } from "react"
import { ArrowLeft, Database, CheckCircle, UploadCloud, Loader2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Card, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"

// We are temporarily removing useToast to isolate the problem.
// import { useToast } from "@/components/ui/use-toast"

// Helper function to test DB connection
async function testDbConnection(connectionDetails: any): Promise<any> {
    const response = await fetch("http://localhost:8000/api/v1/integrations/sql/test-connection", {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(connectionDetails),
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.detail || 'Connection test failed');
    }
    return data;
}

interface DatabasePanelProps {
  onBack: () => void;
  onUploadCsv: (tableName: string, file: File) => Promise<any>;
}

export function DatabasePanel({ onBack, onUploadCsv }: DatabasePanelProps) {
  // const { toast } = useToast(); // Temporarily disabled

  // --- All state remains the same ---
  const [connections, setConnections] = useState([ { id: "pg-1", name: "Production DB", type: "PostgreSQL", host: "prod-db.company.com", status: "connected" } ]);
  const [formData, setFormData] = useState({ name: "Default BonsAI DB", type: "postgresql", host: "bonsai-db", port: "5432", dbname: "bonsai", username: "bonsai_user", password: "bonsai_password" });
  const [isTesting, setIsTesting] = useState(false);
  const [csvTableName, setCsvTableName] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  // --- HANDLER FUNCTIONS ---
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setFormData({ ...formData, [e.target.id]: e.target.value });
  };
  
  const handleTestConnection = async () => {
    setIsTesting(true);
    try {
        const payload = { ...formData, port: parseInt(formData.port) };
        const result = await testDbConnection(payload);
        // 👇 DEBUGGING: Using alert instead of toast
        alert(`SUCCESS: ${result.message}`);
    } catch (error) {
        // 👇 DEBUGGING: Using alert instead of toast
        alert(`ERROR: ${error instanceof Error ? error.message : "An unknown error occurred."}`);
    } finally {
        setIsTesting(false);
    }
  };

  const handleSaveConnection = () => {
      const newConnection = { id: `db-${Date.now()}`, name: formData.name, type: formData.type, host: formData.host, status: "connected" };
      setConnections([...connections, newConnection]);
      // 👇 DEBUGGING: Using alert instead of toast
      alert(`Connection Saved: '${formData.name}' successfully.`);
  };
  
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
      if(e.target.files) setSelectedFile(e.target.files[0]);
  };

  const handleUpload = async () => {
      if (!selectedFile || !csvTableName.trim()) {
          alert("ERROR: Please enter a table name and select a file.");
          return;
      }
      setIsUploading(true);
      try {
          const result = await onUploadCsv(csvTableName, selectedFile);
           // 👇 DEBUGGING: Using alert instead of toast
          alert(`SUCCESS: Table '${result.table_name}' created with ${result.rows_inserted} rows.`);
          
          setCsvTableName("");
          setSelectedFile(null);
          const fileInput = document.getElementById('csv-file-input') as HTMLInputElement;
          if (fileInput) fileInput.value = "";
      } catch (error) {
           // 👇 DEBUGGING: Using alert instead of toast
          alert(`ERROR: ${error instanceof Error ? error.message : "An unknown error occurred."}`);
      } finally {
          setIsUploading(false);
      }
  };


  return (
    // --- The JSX remains exactly the same as your code ---
    <div className="h-screen bg-gray-900 text-white flex flex-col">
      <div className="flex items-center p-4 border-b border-gray-700 bg-gray-800">
        <Button variant="ghost" size="icon" onClick={onBack} className="text-gray-400 hover:text-white mr-3">
          <ArrowLeft className="h-5 w-5" />
        </Button>
        <div>
          <h1 className="text-xl font-bold text-white">SQL Database</h1>
          <p className="text-sm text-gray-400">Connect to your SQL databases</p>
        </div>
      </div>
      <div className="flex-1 overflow-y-auto p-6">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div>
            <h2 className="text-lg font-medium mb-4">Active Connections</h2>
            <div className="space-y-3">
              {connections.map((conn) => (
                <Card key={conn.id} className="bg-gray-800 border-gray-700 p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-3"><Database className="h-5 w-5 text-blue-400" />
                      <div>
                        <h3 className="font-medium text-white">{conn.name}</h3>
                        <p className="text-sm text-gray-400">{conn.type} • {conn.host}</p>
                      </div>
                    </div>
                    <Badge className="bg-green-600 text-white text-xs"><CheckCircle className="h-3 w-3 mr-1" />Connected</Badge>
                  </div>
                </Card>
              ))}
            </div>
            <h2 className="text-lg font-medium mb-4 mt-8">Create Table from CSV</h2>
            <Card className="bg-gray-800 border-gray-700 p-4">
              <CardContent className="space-y-4 pt-6">
                <div>
                  <Label htmlFor="csv-table-name" className="text-sm text-gray-300">Table Name</Label>
                  <Input id="csv-table-name" value={csvTableName} onChange={(e) => setCsvTableName(e.target.value)} placeholder="e.g., product_catalog" className="bg-gray-700 border-gray-600 text-white mt-1"/>
                </div>
                <div>
                  <Label htmlFor="csv-file-input" className="text-sm text-gray-300">CSV File</Label>
                  <Input id="csv-file-input" type="file" accept=".csv" onChange={handleFileChange} className="bg-gray-700 border-gray-600 file:text-pink-300 mt-1"/>
                </div>
                <Button onClick={handleUpload} disabled={isUploading} className="w-full bg-pink-600 hover:bg-pink-700 text-white">
                  {isUploading ? <><Loader2 className="mr-2 h-4 w-4 animate-spin"/> Uploading...</> : <><UploadCloud className="mr-2 h-4 w-4"/>Upload and Create Table</>}
                </Button>
              </CardContent>
            </Card>
          </div>
          <div>
            <h2 className="text-lg font-medium mb-4">Add Connection</h2>
            <Card className="bg-gray-800 border-gray-700 p-4">
              <div className="space-y-4">
                <div>
                  <Label htmlFor="name" className="text-sm text-gray-300">Connection Name</Label>
                  <Input id="name" value={formData.name} onChange={handleInputChange} className="bg-gray-700 border-gray-600 text-white"/>
                </div>
                <div>
                  <Label htmlFor="type" className="text-sm text-gray-300">Database Type</Label>
                  <select id="type" value={formData.type} onChange={handleInputChange} className="w-full mt-1 p-2 bg-gray-700 border border-gray-600 rounded-md text-white">
                    <option value="postgresql">PostgreSQL</option>
                  </select>
                </div>
                <div>
                  <Label htmlFor="host" className="text-sm text-gray-300">Host</Label>
                  <Input id="host" value={formData.host} onChange={handleInputChange} className="bg-gray-700 border-gray-600 text-white"/>
                </div>
                <div>
                  <Label htmlFor="dbname" className="text-sm text-gray-300">Database</Label>
                  <Input id="dbname" value={formData.dbname} onChange={handleInputChange} className="bg-gray-700 border-gray-600 text-white"/>
                </div>
                <div>
                  <Label htmlFor="username" className="text-sm text-gray-300">Username</Label>
                  <Input id="username" value={formData.username} onChange={handleInputChange} className="bg-gray-700 border-gray-600 text-white"/>
                </div>
                <div>
                  <Label htmlFor="password" className="text-sm text-gray-300">Password</Label>
                  <Input id="password" type="password" value={formData.password} onChange={handleInputChange} className="bg-gray-700 border-gray-600 text-white"/>
                </div>
                <div className="flex space-x-2 pt-2">
                    <Button onClick={handleTestConnection} disabled={isTesting} variant="outline" className="w-full">
                        {isTesting ? <><Loader2 className="mr-2 h-4 w-4 animate-spin"/> Testing...</> : "Test Connection"}
                    </Button>
                    <Button onClick={handleSaveConnection} className="w-full bg-pink-600 hover:bg-pink-700 text-white">
                      Connect Database
                    </Button>
                </div>
              </div>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}