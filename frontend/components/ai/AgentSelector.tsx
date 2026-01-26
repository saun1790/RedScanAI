'use client';

import React, { useState, useEffect } from 'react';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Info, Eye, Activity, Shield } from 'lucide-react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

interface Agent {
  id: string;
  name: string;
  description: string;
  type: string;
  safety_level: string;
}

interface AgentSelectorProps {
  value: string;
  onChange: (agentId: string) => void;
  disabled?: boolean;
}

export default function AgentSelector({
  value,
  onChange,
  disabled = false,
}: AgentSelectorProps) {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const loadAgents = async () => {
      try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || ''}/ai-agents`);
        if (response.ok) {
          const data = await response.json();
          
          // Sort agents: Passive first, then Custom, then Active
          const sortedAgents = (data.agents || []).sort((a: Agent, b: Agent) => {
            // Classify as passive (0), custom (1), or active (2)
            const getCategory = (type: string) => {
              if (type === 'active') return 2;
              if (type === 'custom') return 1;
              return 0; // passive, reconnaissance, etc.
            };
            
            const aCategory = getCategory(a.type);
            const bCategory = getCategory(b.type);
            
            if (aCategory !== bCategory) {
              return aCategory - bCategory;
            }
            
            // If same category, sort by name
            return a.name.localeCompare(b.name);
          });
          
          setAgents(sortedAgents);
          
          // Set default if no value
          if (!value && sortedAgents.length > 0) {
            onChange(sortedAgents[0].id);
          }
        }
      } catch (error) {
        console.error('Error loading agents:', error);
      } finally {
        setIsLoading(false);
      }
    };

    loadAgents();
  }, []);

  const selectedAgent = agents.find((a) => a.id === value);

  const getAgentIcon = (safetyLevel: string) => {
    switch (safetyLevel) {
      case 'passive':
        return <Eye className="w-4 h-4" />;
      case 'active':
        return <Activity className="w-4 h-4" />;
      default:
        return <Shield className="w-4 h-4" />;
    }
  };

  const getSafetyColor = (safetyLevel: string) => {
    switch (safetyLevel) {
      case 'passive':
        return 'bg-blue-500/10 text-blue-400 border-blue-500/20';
      case 'active':
        return 'bg-orange-500/10 text-orange-400 border-orange-500/20';
      default:
        return 'bg-gray-500/10 text-gray-400 border-gray-500/20';
    }
  };

  return (
    <div className="space-y-4">
      <Label className="text-base font-semibold flex items-center gap-2">
        <Shield className="w-5 h-5" />
        AI Agent Selection
      </Label>

      <Select value={value} onValueChange={onChange} disabled={disabled || isLoading}>
        <SelectTrigger className="w-full bg-gray-800 border-gray-700 h-14 text-base">
          <SelectValue placeholder="Select an AI agent..." />
        </SelectTrigger>
        <SelectContent
          className="bg-gray-800 border-gray-700 max-h-[300px]"
          position="popper"
          sideOffset={5}
        >
          {agents.map((agent, index) => {
            // Classify agent category
            const getAgentCategory = (type: string) => {
              if (type === 'active') return 'active';
              if (type === 'custom') return 'custom';
              return 'passive';
            };
            
            const currentCategory = getAgentCategory(agent.type);
            const previousCategory = index > 0 ? getAgentCategory(agents[index - 1].type) : null;
            
            // Show separator when category changes
            const showPassiveSeparator = index === 0 && currentCategory === 'passive';
            const showCustomSeparator = previousCategory === 'passive' && currentCategory === 'custom';
            const showActiveSeparator = (previousCategory === 'passive' || previousCategory === 'custom') && currentCategory === 'active';
            
            return (
              <React.Fragment key={agent.id}>
                {showPassiveSeparator && (
                  <div className="px-2 py-1.5 text-xs font-semibold text-blue-400 bg-blue-900/20 border-b border-blue-800/30">
                    👁️ Passive Agents (Read-Only)
                  </div>
                )}
                {showCustomSeparator && (
                  <div className="px-2 py-1.5 text-xs font-semibold text-purple-400 bg-purple-900/20 border-b border-purple-800/30">
                    ⚙️ Custom Agents (Hybrid Mode)
                  </div>
                )}
                {showActiveSeparator && (
                  <div className="px-2 py-1.5 text-xs font-semibold text-orange-400 bg-orange-900/20 border-b border-orange-800/30">
                    ⚡ Active Agents (Execute Commands)
                  </div>
                )}
                <SelectItem value={agent.id} className="hover:bg-gray-700 py-3">
                  <div className="flex items-center gap-3 py-1">
                    <div className={`p-2 rounded ${getSafetyColor(agent.safety_level)}`}>
                      {getAgentIcon(agent.safety_level)}
                    </div>
                    <div className="flex-1">
                      <div className="font-semibold text-base">{agent.name}</div>
                      <div className="text-xs text-gray-400 mt-0.5">{agent.description}</div>
                    </div>
                    <Badge
                      variant="outline"
                      className={`capitalize text-xs ${getSafetyColor(agent.safety_level)}`}
                    >
                      {agent.type}
                    </Badge>
                  </div>
                </SelectItem>
              </React.Fragment>
            );
          })}
        </SelectContent>
      </Select>

      {/* Selected Agent Info */}
      {selectedAgent && (
        <div className="flex items-start gap-2 p-2.5 bg-blue-500/10 border border-blue-500/20 rounded-lg">
          <Info className="w-3.5 h-3.5 text-blue-400 flex-shrink-0 mt-0.5" />
          <div className="text-xs text-blue-200">
            <span className="font-medium">
              {selectedAgent.safety_level === 'passive' ? 'Safe Mode: ' : 'Active Mode: '}
            </span>
            <span className="text-blue-300/90">
              {selectedAgent.safety_level === 'passive'
                ? 'Passive reconnaissance only, no target modification'
                : 'Controlled exploitation tests allowed'}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
