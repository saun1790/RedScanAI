'use client';

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import AgentCard from '@/components/ai/AgentCard';
import AgentEditModal from '@/components/ai/AgentEditModal';
import { 
  Brain, 
  Search, 
  RefreshCw, 
  Info,
  Loader2,
  AlertCircle
} from 'lucide-react';
import { toast } from 'sonner';

interface Agent {
  id: string;
  name: string;
  description: string;
  type: string;
  safety_level: string;
  version: string;
  system_prompt: string;
  capabilities?: string[];
  limitations?: string[];
}

export default function AgentManagementPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [filteredAgents, setFilteredAgents] = useState<Agent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedAgent, setSelectedAgent] = useState<Agent | null>(null);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);

  // Load agents
  const loadAgents = async () => {
    try {
      setIsLoading(true);
      const response = await fetch('http://localhost:8000/ai-agents');
      
      if (!response.ok) {
        throw new Error('Error al cargar agentes');
      }

      const data = await response.json();
      setAgents(data.agents || []);
      setFilteredAgents(data.agents || []);
    } catch (error: any) {
      console.error('Error loading agents:', error);
      toast({
        title: 'Error',
        description: error.message || 'No se pudieron cargar los agentes',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadAgents();
  }, []);

  // Filter agents based on search
  useEffect(() => {
    if (!searchTerm.trim()) {
      setFilteredAgents(agents);
    } else {
      const term = searchTerm.toLowerCase();
      const filtered = agents.filter(
        (agent) =>
          agent.name.toLowerCase().includes(term) ||
          agent.description.toLowerCase().includes(term) ||
          agent.type.toLowerCase().includes(term) ||
          agent.safety_level.toLowerCase().includes(term)
      );
      setFilteredAgents(filtered);
    }
  }, [searchTerm, agents]);

  const handleEditAgent = (agent: Agent) => {
    setSelectedAgent(agent);
    setIsEditModalOpen(true);
  };

  const handleSaveAgent = async (updatedData: any) => {
    if (!selectedAgent) return;

    try {
      const response = await fetch(
        `http://localhost:8000/ai-agents/${selectedAgent.id}`,
        {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
          },
          credentials: 'include',
          body: JSON.stringify(updatedData),
        }
      );

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Error al actualizar el agente');
      }

      // Reload agents
      await loadAgents();

      toast({
        title: 'Agente actualizado',
        description: 'Los cambios se guardaron correctamente',
      });
    } catch (error: any) {
      throw error; // Re-throw to be handled by modal
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className="p-3 bg-purple-500/10 rounded-lg">
                <Brain className="w-8 h-8 text-purple-400" />
              </div>
              <div>
                <h1 className="text-3xl font-bold text-white">
                  AI Agents Management
                </h1>
                <p className="text-gray-400">
                  Manage and customize AI security agents
                </p>
              </div>
            </div>
            <Button
              onClick={loadAgents}
              variant="outline"
              className="gap-2"
              disabled={isLoading}
            >
              {isLoading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <RefreshCw className="w-4 h-4" />
              )}
              Reload
            </Button>
          </div>

          {/* Info Card */}
          <Card className="bg-blue-500/10 border-blue-500/20">
            <CardContent className="p-4">
              <div className="flex items-start gap-3">
                <Info className="w-5 h-5 text-blue-400 flex-shrink-0 mt-0.5" />
                <div className="text-sm text-blue-200">
                  <p className="font-semibold mb-1">How it works?</p>
                  <p>
                    Click on a card to view agent details. The card will flip showing
                    the system prompt, capabilities, and limitations. Use the "Edit"
                    button to modify the configuration.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Search Bar */}
        <div className="mb-6">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
            <Input
              type="text"
              placeholder="Search agents by name, type, or safety level..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-10 bg-gray-800 border-gray-700"
            />
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <Card className="bg-gray-800/50 border-gray-700">
            <CardContent className="p-4">
              <div className="text-sm text-gray-400">Total Agents</div>
              <div className="text-2xl font-bold text-white">{agents.length}</div>
            </CardContent>
          </Card>
          <Card className="bg-gray-800/50 border-gray-700">
            <CardContent className="p-4">
              <div className="text-sm text-gray-400">Passive Mode</div>
              <div className="text-2xl font-bold text-blue-400">
                {agents.filter((a) => a.safety_level === 'passive').length}
              </div>
            </CardContent>
          </Card>
          <Card className="bg-gray-800/50 border-gray-700">
            <CardContent className="p-4">
              <div className="text-sm text-gray-400">Active Mode</div>
              <div className="text-2xl font-bold text-orange-400">
                {agents.filter((a) => a.safety_level === 'active').length}
              </div>
            </CardContent>
          </Card>
          <Card className="bg-gray-800/50 border-gray-700">
            <CardContent className="p-4">
              <div className="text-sm text-gray-400">Filtered</div>
              <div className="text-2xl font-bold text-white">
                {filteredAgents.length}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Agents Grid */}
        {isLoading ? (
          <div className="flex items-center justify-center h-64">
            <div className="text-center">
              <Loader2 className="w-12 h-12 text-purple-400 animate-spin mx-auto mb-4" />
              <p className="text-gray-400">Loading agents...</p>
            </div>
          </div>
        ) : filteredAgents.length === 0 ? (
          <Card className="bg-gray-800/50 border-gray-700">
            <CardContent className="p-12 text-center">
              <AlertCircle className="w-12 h-12 text-gray-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-white mb-2">
                No agents found
              </h3>
              <p className="text-gray-400">
                {searchTerm
                  ? 'Try different search terms'
                  : 'No agents configured in the system'}
              </p>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredAgents.map((agent) => (
              <AgentCard
                key={agent.id}
                agent={agent}
                onEdit={handleEditAgent}
              />
            ))}
          </div>
        )}
      </div>

      {/* Edit Modal */}
      <AgentEditModal
        agent={selectedAgent}
        isOpen={isEditModalOpen}
        onClose={() => {
          setIsEditModalOpen(false);
          setSelectedAgent(null);
        }}
        onSave={handleSaveAgent}
      />
    </div>
  );
}
