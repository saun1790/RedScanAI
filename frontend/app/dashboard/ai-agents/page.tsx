'use client';

import React, { useState, useEffect } from 'react';
import { useSession } from 'next-auth/react';
import { useRouter } from 'next/navigation';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import AgentCard from '@/components/ai/AgentCard';
import AgentEditModal from '@/components/ai/AgentEditModal';
import AgentCreateModal from '@/components/ai/AgentCreateModal';
import {
  Brain,
  Search,
  RefreshCw,
  Loader2,
  AlertCircle,
  ShieldX,
  ChevronLeft,
  ChevronRight,
  Copy,
  Filter,
  Plus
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
  const { data: session, status } = useSession();
  const router = useRouter();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [filteredAgents, setFilteredAgents] = useState<Agent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedAgent, setSelectedAgent] = useState<Agent | null>(null);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [cloneData, setCloneData] = useState<Agent | null>(null);

  // Pagination state
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 6;

  // Filter state
  const [safetyLevelFilter, setSafetyLevelFilter] = useState<string>('all');
  const [typeFilter, setTypeFilter] = useState<string>('all');

  // Debug: Log session info
  useEffect(() => {
    console.log('🔍 AI Agents Page - Session Debug:', {
      status,
      user: session?.user,
      canUseAI: session?.user?.canUseAI,
      aiAnalysisEnabled: session?.user?.aiAnalysisEnabled,
      role: session?.user?.role
    });
  }, [status, session]);

  // Check if user has AI access
  useEffect(() => {
    if (status === 'authenticated' && !session?.user?.canUseAI) {
      console.log('❌ AI Access Denied - canUseAI is:', session?.user?.canUseAI);
      toast.error('Access Denied', {
        description: 'You do not have permission to access AI Agents. Please contact your administrator.',
      });
      router.push('/dashboard');
    }
  }, [status, session, router]);

  // Load agents
  const loadAgents = async () => {
    try {
      setIsLoading(true);
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || ''}/ai-agents`);
      
      if (!response.ok) {
        throw new Error('Error al cargar agentes');
      }

      const data = await response.json();
      setAgents(data.agents || []);
      setFilteredAgents(data.agents || []);
    } catch (error: any) {
      console.error('Error loading agents:', error);
      toast.error(error.message || 'No se pudieron cargar los agentes');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadAgents();
  }, []);

  // Filter agents based on search and filters
  useEffect(() => {
    let filtered = [...agents]; // Create a copy to avoid mutation

    // Search filter
    if (searchTerm.trim()) {
      const term = searchTerm.toLowerCase();
      filtered = filtered.filter(
        (agent) =>
          agent.name.toLowerCase().includes(term) ||
          agent.description.toLowerCase().includes(term) ||
          agent.type.toLowerCase().includes(term) ||
          agent.safety_level.toLowerCase().includes(term)
      );
    }

    // Safety level filter
    if (safetyLevelFilter !== 'all') {
      filtered = filtered.filter((agent) => agent.safety_level === safetyLevelFilter);
    }

    // Type filter
    if (typeFilter !== 'all') {
      filtered = filtered.filter((agent) => agent.type === typeFilter);
    }

    // Sort: Protected agents first
    const PROTECTED_AGENTS = [
      'passive-recon-v1',
      'active-exploit-v1',
      'balanced-agent-v1',
      'stealth-recon-v1'
    ];
    
    const sorted = filtered.sort((a, b) => {
      const aProtected = PROTECTED_AGENTS.includes(a.id);
      const bProtected = PROTECTED_AGENTS.includes(b.id);
      
      if (aProtected && !bProtected) return -1;
      if (!aProtected && bProtected) return 1;
      return 0; // Keep original order for same type
    });

    setFilteredAgents(sorted);
    setCurrentPage(1); // Reset to page 1 when filters change
  }, [searchTerm, agents, safetyLevelFilter, typeFilter]);

  const handleEditAgent = (agent: Agent) => {
    setSelectedAgent(agent);
    setIsEditModalOpen(true);
  };

  const handleSaveAgent = async (updatedData: any) => {
    if (!selectedAgent) return;

    try {
      const response = await fetch(
        `/api/ai-agents/${selectedAgent.id}`,
        {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(updatedData),
        }
      );

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || error.detail || 'Error al actualizar el agente');
      }

      // Reload agents
      await loadAgents();

      toast.success('Agent updated', {
        description: 'Changes saved successfully',
      });
    } catch (error: any) {
      throw error; // Re-throw to be handled by modal
    }
  };

  const handleCreateAgent = async (agentData: any) => {
    try {
      const response = await fetch('/api/ai-agents', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...agentData,
          version: '1.0.0',
        }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || error.detail || 'Error creating agent');
      }

      await loadAgents();
    } catch (error: any) {
      throw error; // Re-throw to be handled by modal
    }
  };

  const handleCloneAgent = (agent: Agent) => {
    // Set clone data and open create modal
    setCloneData(agent);
    setIsCreateModalOpen(true);
  };

  const handleDeleteAgent = async (agent: Agent) => {
    // Use toast.promise for better UX without ugly confirm popup
    toast.promise(
      async () => {
        const response = await fetch(`/api/ai-agents/${agent.id}`, {
          method: 'DELETE',
          headers: {
            'Content-Type': 'application/json',
          },
        });

        if (!response.ok) {
          let errorMessage = 'Error deleting agent';
          try {
            const error = await response.json();
            errorMessage = error.error || error.detail || errorMessage;
          } catch {
            errorMessage = `HTTP ${response.status}: ${response.statusText}`;
          }
          throw new Error(errorMessage);
        }

        // Try to parse JSON response, but don't fail if empty
        let result;
        try {
          result = await response.json();
        } catch {
          result = { status: 'deleted' };
        }

        // Reload agents
        await loadAgents();
        
        return result;
      },
      {
        loading: `Deleting "${agent.name}"...`,
        success: `"${agent.name}" deleted successfully`,
        error: (err) => err.message || 'Failed to delete agent',
      }
    );
  };

  // Calculate pagination
  const totalPages = Math.ceil(filteredAgents.length / itemsPerPage);
  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;
  const paginatedAgents = filteredAgents.slice(startIndex, endIndex);

  // Show loading or access denied state
  if (status === 'loading') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950">
        <div className="text-center">
          <Brain className="h-12 w-12 text-purple-600 dark:text-green-500 animate-pulse mx-auto mb-4" />
          <p className="text-slate-600 dark:text-slate-400">Checking access...</p>
        </div>
      </div>
    );
  }

  if (status === 'authenticated' && !session?.user?.canUseAI) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950">
        <Card className="max-w-md border-red-200 dark:border-red-800">
          <CardHeader>
            <div className="flex items-center gap-3 mb-2">
              <div className="p-3 bg-red-100 dark:bg-red-900/30 rounded-lg">
                <ShieldX className="h-8 w-8 text-red-600 dark:text-red-400" />
              </div>
              <div>
                <CardTitle className="text-red-600 dark:text-red-400">Access Denied</CardTitle>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-slate-600 dark:text-slate-400 mb-4">
              You do not have permission to access AI Agents. This feature requires AI access enabled on your account.
            </p>
            <p className="text-sm text-slate-500 dark:text-slate-500 mb-4">
              Please contact your administrator to request AI access.
            </p>
            <Button
              onClick={() => router.push('/dashboard')}
              className="w-full"
            >
              Return to Dashboard
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Check if user is admin
  const isAdmin = session?.user?.role === 'ADMIN' || session?.user?.role === 'SUPER_ADMIN';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Brain className="h-8 w-8 text-purple-600 dark:text-purple-400" />
            AI Agents
          </h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            Manage and customize AI security agents
          </p>
        </div>
        {isAdmin && (
          <Button
            onClick={() => setIsCreateModalOpen(true)}
            className="gap-2 bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700"
          >
            <Plus className="w-4 h-4" />
            Create Agent
          </Button>
        )}
      </div>

      {/* Search and Filters */}
      <div className="space-y-4">
        {/* Search Bar */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
          <Input
              type="text"
              placeholder="Search agents by name, type, or safety level..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-10 bg-white dark:bg-gray-800 border-slate-300 dark:border-gray-700"
            />
          </div>

          {/* Filters */}
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <Filter className="w-4 h-4 text-slate-600 dark:text-gray-400" />
              <span className="text-sm font-medium text-slate-600 dark:text-gray-400">
                Filters:
              </span>
            </div>

            <Select value={safetyLevelFilter} onValueChange={setSafetyLevelFilter}>
              <SelectTrigger className="w-[180px] bg-white dark:bg-gray-800">
                <SelectValue placeholder="Safety Level" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Safety Levels</SelectItem>
                <SelectItem value="passive">Passive</SelectItem>
                <SelectItem value="active">Active</SelectItem>
              </SelectContent>
            </Select>

            <Select value={typeFilter} onValueChange={setTypeFilter}>
              <SelectTrigger className="w-[180px] bg-white dark:bg-gray-800">
                <SelectValue placeholder="Agent Type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Types</SelectItem>
                <SelectItem value="reconnaissance">Reconnaissance</SelectItem>
                <SelectItem value="active">Active</SelectItem>
                <SelectItem value="custom">Custom</SelectItem>
                <SelectItem value="passive">Passive</SelectItem>
              </SelectContent>
            </Select>

            {(safetyLevelFilter !== 'all' || typeFilter !== 'all' || searchTerm) && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setSafetyLevelFilter('all');
                  setTypeFilter('all');
                  setSearchTerm('');
                }}
                className="text-xs"
              >
                Clear Filters
              </Button>
            )}
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <Card 
            className="bg-white dark:bg-gray-800/50 border-slate-200 dark:border-gray-700 cursor-pointer hover:shadow-lg transition-shadow"
            onClick={() => {
              setSafetyLevelFilter('all');
              setTypeFilter('all');
              setSearchTerm('');
            }}
          >
            <CardContent className="p-4">
              <div className="text-sm text-slate-600 dark:text-gray-400">Total Agents</div>
              <div className="text-2xl font-bold text-slate-900 dark:text-white hover:text-purple-600 dark:hover:text-purple-400 transition-colors">{agents.length}</div>
            </CardContent>
          </Card>
          <Card 
            className="bg-white dark:bg-gray-800/50 border-slate-200 dark:border-gray-700 cursor-pointer hover:shadow-lg transition-shadow"
            onClick={() => {
              setSafetyLevelFilter('passive');
              setTypeFilter('all');
            }}
          >
            <CardContent className="p-4">
              <div className="text-sm text-slate-600 dark:text-gray-400">Passive Mode</div>
              <div className="text-2xl font-bold text-blue-600 dark:text-blue-400 hover:text-blue-700 dark:hover:text-blue-300 transition-colors">
                {agents.filter((a) => a.safety_level === 'passive').length}
              </div>
            </CardContent>
          </Card>
          <Card 
            className="bg-white dark:bg-gray-800/50 border-slate-200 dark:border-gray-700 cursor-pointer hover:shadow-lg transition-shadow"
            onClick={() => {
              setSafetyLevelFilter('active');
              setTypeFilter('all');
            }}
          >
            <CardContent className="p-4">
              <div className="text-sm text-slate-600 dark:text-gray-400">Active Mode</div>
              <div className="text-2xl font-bold text-orange-600 dark:text-orange-400 hover:text-orange-700 dark:hover:text-orange-300 transition-colors">
                {agents.filter((a) => a.safety_level === 'active').length}
              </div>
            </CardContent>
          </Card>
          <Card className="bg-white dark:bg-gray-800/50 border-slate-200 dark:border-gray-700">
            <CardContent className="p-4">
              <div className="text-sm text-slate-600 dark:text-gray-400">Filtered</div>
              <div className="text-2xl font-bold text-slate-900 dark:text-white">
                {filteredAgents.length}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Agents Grid */}
        {isLoading ? (
          <div className="flex items-center justify-center h-64">
            <div className="text-center">
              <Loader2 className="w-12 h-12 text-purple-600 dark:text-purple-400 animate-spin mx-auto mb-4" />
              <p className="text-slate-600 dark:text-gray-400">Loading agents...</p>
            </div>
          </div>
        ) : filteredAgents.length === 0 ? (
          <Card className="bg-white dark:bg-gray-800/50 border-slate-200 dark:border-gray-700">
            <CardContent className="p-12 text-center">
              <AlertCircle className="w-12 h-12 text-slate-400 dark:text-gray-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">
                No agents found
              </h3>
              <p className="text-slate-600 dark:text-gray-400">
                {searchTerm
                  ? 'Try different search terms'
                  : 'No agents configured in the system'}
              </p>
            </CardContent>
          </Card>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {paginatedAgents.map((agent) => (
                <AgentCard
                  key={agent.id}
                  agent={agent}
                  onEdit={isAdmin ? handleEditAgent : undefined}
                  onClone={isAdmin ? handleCloneAgent : undefined}
                  onDelete={isAdmin ? handleDeleteAgent : undefined}
                  isAdmin={isAdmin}
                />
              ))}
            </div>

            {/* Pagination Controls */}
            {totalPages > 1 && (
              <div className="mt-8 flex items-center justify-center gap-4">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage((prev) => Math.max(1, prev - 1))}
                  disabled={currentPage === 1}
                  className="gap-2"
                >
                  <ChevronLeft className="w-4 h-4" />
                  Previous
                </Button>

                <div className="flex items-center gap-2">
                  <span className="text-sm text-slate-600 dark:text-gray-400">
                    Page {currentPage} of {totalPages}
                  </span>
                  <span className="text-xs text-slate-500 dark:text-gray-500">
                    ({filteredAgents.length} agent{filteredAgents.length !== 1 ? 's' : ''})
                  </span>
                </div>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage((prev) => Math.min(totalPages, prev + 1))}
                  disabled={currentPage === totalPages}
                  className="gap-2"
                >
                  Next
                  <ChevronRight className="w-4 h-4" />
                </Button>
              </div>
            )}
          </>
        )}

      {/* Create Modal */}
      <AgentCreateModal
        isOpen={isCreateModalOpen}
        onClose={() => {
          setIsCreateModalOpen(false);
          setCloneData(null);
        }}
        onSave={handleCreateAgent}
        cloneData={cloneData}
      />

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
