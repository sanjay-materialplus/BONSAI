import { useState } from 'react';
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/hooks/use-toast";

interface WebsiteIndexerPanelProps {
    onIndexingStatusChange: (status: string) => void;
    onIndexingComplete: () => void;
    isIndexing: boolean;
    onClose: () => void;
    checkIndexingStatus: (indexName: string) => Promise<any>;
    isIndexingComplete: boolean;
}

export function WebsiteIndexerPanel({ onIndexingStatusChange, onIndexingComplete, isIndexing, onClose, checkIndexingStatus, isIndexingComplete }: WebsiteIndexerPanelProps) {
    const [url, setUrl] = useState('');
    const [indexName, setIndexName] = useState('default');
    const [newIndexName, setNewIndexName] = useState('');
    const { toast } = useToast();

    const handleIndexWebsite = async () => {
        if (!url) {
            toast({ title: 'Error', description: 'Please provide a URL.' });
            return;
        }

        if (!indexName) {
            toast({ title: 'Error', description: 'Please provide an index name.' });
            return;
        }

        onIndexingStatusChange("Indexing in progress...");
        
        try {
            const response = await fetch('http://localhost:8000/api/v1/index-website', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url, index_name: indexName }),
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ detail: 'Failed to start indexing' }));
                throw new Error(errorData.detail || 'Failed to start indexing');
            }

            const data = await response.json();
            onIndexingStatusChange(data.message || "Indexing complete. You can now ask questions about the indexed content.");
            onIndexingComplete();
        } catch (error) {
            console.error('Error indexing website:', error);
            onIndexingStatusChange(`Indexing failed: ${error instanceof Error ? error.message : 'Unknown error'}`);
        }
    };

    const handleCreateIndex = async () => {
        if (!newIndexName.trim()) {
            toast({ title: 'Error', description: 'Please enter a name for the new index.' });
            return;
        }

        try {
            // In a real implementation, you might want to create actual database structures
            // For now, we'll just add it to our local state
            setIndexName(newIndexName.trim());
            toast({ title: 'Success', description: `Index '${newIndexName.trim()}' selected.` });
            setNewIndexName('');
        } catch (error) {
            console.error('Error creating index:', error);
            toast({ title: 'Error', description: 'Failed to create index.' });
        }
    };

    const handleCheckIndexStatus = async () => {
        if (!indexName) {
            toast({ title: 'Error', description: 'Please provide an index name.' });
            return;
        }

        try {
            const status = await checkIndexingStatus(indexName);
            if (status) {
                if (status.status === 'completed') {
                    toast({ 
                        title: 'Index Status', 
                        description: `Index '${indexName}' contains ${status.document_count} documents.` 
                    });
                } else {
                    toast({ 
                        title: 'Index Status', 
                        description: `Status: ${status.status}` 
                    });
                }
            } else {
                toast({ title: 'Error', description: 'Failed to check index status.' });
            }
        } catch (error) {
            console.error('Error checking index status:', error);
            toast({ title: 'Error', description: 'Failed to check index status.' });
        }
    };

    return (
        <div className="p-4 space-y-4">
            <div className="flex justify-between items-center">
                <h3 className="text-lg font-medium">Website Indexer</h3>
                {isIndexingComplete && (
                    <Button 
                        variant="ghost" 
                        size="sm" 
                        onClick={onClose}
                    >
                        Close
                    </Button>
                )}
            </div>
            
            <p className="text-sm text-gray-500">
                Enter a URL to scrape and index its content into a pgvector database.
            </p>
            
            <div className="space-y-3">
                <div>
                    <label className="text-sm font-medium text-gray-300">Website URL</label>
                    <Input
                        type="url"
                        placeholder="https://example.com"
                        value={url}
                        onChange={(e) => setUrl(e.target.value)}
                        disabled={isIndexing}
                    />
                </div>
                
                <div>
                    <label className="text-sm font-medium text-gray-300">Index Name</label>
                    <div className="flex space-x-2">
                        <Input
                            type="text"
                            placeholder="default"
                            value={indexName}
                            onChange={(e) => setIndexName(e.target.value)}
                            disabled={isIndexing}
                        />
                        <Button 
                            onClick={handleCreateIndex} 
                            disabled={isIndexing || !newIndexName.trim()}
                        >
                            Create
                        </Button>
                    </div>
                    <Input
                        type="text"
                        placeholder="New index name"
                        value={newIndexName}
                        onChange={(e) => setNewIndexName(e.target.value)}
                        className="mt-2"
                        disabled={isIndexing}
                    />
                </div>
            </div>
            
            <div className="flex space-x-2">
                <Button 
                    onClick={handleIndexWebsite} 
                    disabled={isIndexing || !url || !indexName}
                    className="flex-1"
                >
                    {isIndexing ? 'Indexing...' : 'Index Website'}
                </Button>
                <Button 
                    variant="outline"
                    onClick={handleCheckIndexStatus}
                    disabled={isIndexing}
                >
                    Check Status
                </Button>
            </div>
            
            {isIndexing && (
                <div className="pt-2">
                    <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                        <div className="h-full bg-yellow-500 rounded-full animate-pulse" style={{ width: '50%' }}></div>
                    </div>
                    <p className="text-xs text-gray-400 mt-1 text-center">Indexing in progress...</p>
                </div>
            )}
            
            <div className="pt-4 border-t border-gray-700">
                <h4 className="text-md font-medium mb-2">Indexing Status</h4>
                <p className="text-sm text-gray-500">
                    After indexing is complete, you can ask questions about the indexed content in the chat.
                </p>
            </div>
        </div>
    );
}
