'use client';

import React, { useState } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Shield,
  Activity,
  AlertTriangle,
  Edit,
  Eye,
  ChevronRight,
  Zap,
  Target,
  Search,
  Lock,
  Unlock,
  FileSearch,
  Copy,
  Trash2
} from 'lucide-react';

interface AgentCardProps {
  agent: {
    id: string;
    name: string;
    description: string;
    type: string;
    safety_level: string;
    version: string;
    system_prompt: string;
    capabilities?: string[];
    limitations?: string[];
  };
  onEdit?: (agent: any) => void;
  onClone?: (agent: any) => void;
  onDelete?: (agent: any) => void;
  isAdmin?: boolean;
}

export default function AgentCard({ agent, onEdit, onClone, onDelete, isAdmin = false }: AgentCardProps) {
  const [isFlipped, setIsFlipped] = useState(false);

  // Check if agent is protected
  const PROTECTED_AGENTS = [
    'passive-recon-v1',
    'active-exploit-v1',
    'balanced-agent-v1',
    'stealth-recon-v1'
  ];
  const isProtected = PROTECTED_AGENTS.includes(agent.id);

  // Get icon and color based on agent type
  const getAgentIcon = () => {
    switch (agent.safety_level) {
      case 'passive':
        return <Eye className="w-6 h-6" />;
      case 'active':
        return <Activity className="w-6 h-6" />;
      case 'critical':
        return <AlertTriangle className="w-6 h-6" />;
      default:
        return <Shield className="w-6 h-6" />;
    }
  };

  const getSafetyColor = () => {
    switch (agent.safety_level) {
      case 'passive':
        return 'bg-blue-100 dark:bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-200 dark:border-blue-500/20';
      case 'active':
        return 'bg-orange-100 dark:bg-orange-500/10 text-orange-600 dark:text-orange-400 border-orange-200 dark:border-orange-500/20';
      case 'critical':
        return 'bg-red-100 dark:bg-red-500/10 text-red-600 dark:text-red-400 border-red-200 dark:border-red-500/20';
      default:
        return 'bg-slate-100 dark:bg-gray-500/10 text-slate-600 dark:text-gray-400 border-slate-200 dark:border-gray-500/20';
    }
  };

  const getTypeIcon = () => {
    if (agent.type === 'passive') return '👁️';
    if (agent.type === 'active') return '⚡';
    if (agent.type === 'custom') return '🎯';
    if (agent.type === 'reconnaissance') return '🔍';
    return '🤖';
  };

  // Get feature tags based on agent characteristics
  const getFeatureTags = () => {
    const tags: { label: string; icon: any; color: string }[] = [];

    // Based on agent ID and type
    if (agent.id.includes('exploit') || agent.id.includes('active')) {
      tags.push({ label: 'Exploitation', icon: Target, color: 'bg-red-500/10 text-red-600 dark:text-red-400 border-red-500/30' });
      tags.push({ label: 'Command Execution', icon: Unlock, color: 'bg-orange-500/10 text-orange-600 dark:text-orange-400 border-orange-500/30' });
    } else if (agent.id.includes('balanced')) {
      tags.push({ label: 'Balanced Testing', icon: Activity, color: 'bg-yellow-500/10 text-yellow-600 dark:text-yellow-400 border-yellow-500/30' });
      tags.push({ label: 'Safe Active', icon: Shield, color: 'bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/30' });
    } else if (agent.id.includes('passive') || agent.id.includes('stealth')) {
      tags.push({ label: 'Reconnaissance', icon: Search, color: 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/30' });
      tags.push({ label: 'Read-Only', icon: Lock, color: 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/30' });
    }

    // Safety level tags
    if (agent.safety_level === 'passive') {
      tags.push({ label: 'Zero Risk', icon: Shield, color: 'bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/30' });
    } else if (agent.safety_level === 'active') {
      tags.push({ label: 'Moderate Risk', icon: AlertTriangle, color: 'bg-yellow-500/10 text-yellow-600 dark:text-yellow-400 border-yellow-500/30' });
    }

    // Add stealth tag if applicable
    if (agent.id.includes('stealth')) {
      tags.push({ label: 'Stealth Mode', icon: Eye, color: 'bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/30' });
    }

    return tags.slice(0, 3); // Max 3 tags to avoid clutter
  };

  return (
    <div className="h-[400px]" style={{ perspective: '1000px' }}>
      <div
        className={`relative w-full h-full transition-all duration-700 cursor-pointer`}
        style={{
          transformStyle: 'preserve-3d',
          transform: isFlipped ? 'rotateY(180deg)' : 'rotateY(0deg)',
        }}
        onClick={() => setIsFlipped(!isFlipped)}
      >
        {/* FRONT SIDE */}
        <Card 
          className={`absolute w-full h-full border-2 ${getSafetyColor()} hover:shadow-xl transition-all duration-300`}
          style={{
            backfaceVisibility: 'hidden',
            WebkitBackfaceVisibility: 'hidden',
          }}
        >
          <CardContent className="p-6 h-full flex flex-col">
            {/* Header */}
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center gap-3">
                <div className={`p-3 rounded-lg ${getSafetyColor()}`}>
                  {getAgentIcon()}
                </div>
                <div className="text-3xl">{getTypeIcon()}</div>
              </div>
              <div className="flex flex-col gap-2 items-end">
                <Badge variant="outline" className="text-xs">
                  v{agent.version}
                </Badge>
                {isProtected && (
                  <Badge variant="outline" className="text-xs bg-yellow-50 dark:bg-yellow-900/20 text-yellow-700 dark:text-yellow-400 border-yellow-300 dark:border-yellow-600 flex items-center gap-1">
                    <Lock className="w-3 h-3" />
                    Protected
                  </Badge>
                )}
              </div>
            </div>

            {/* Title */}
            <h3 className="text-xl font-bold mb-2 text-slate-900 dark:text-white">
              {agent.name}
            </h3>

            {/* Description */}
            <p className="text-sm text-slate-600 dark:text-gray-400 mb-4 line-clamp-2">
              {agent.description}
            </p>

            {/* Feature Tags */}
            <div className="space-y-2 mb-4">
              <div className="flex flex-wrap gap-2">
                {getFeatureTags().map((tag, idx) => {
                  const Icon = tag.icon;
                  return (
                    <Badge
                      key={idx}
                      className={`${tag.color} border flex items-center gap-1.5 px-2 py-1`}
                    >
                      <Icon className="w-3 h-3" />
                      <span className="text-xs font-medium">{tag.label}</span>
                    </Badge>
                  );
                })}
              </div>
              {/* Safety level badge */}
              <div className="flex items-center gap-2">
                <Badge className={`${getSafetyColor()} capitalize text-xs`}>
                  {agent.safety_level} Mode
                </Badge>
                <Badge variant="outline" className="capitalize text-xs">
                  {agent.type}
                </Badge>
              </div>
            </div>

            {/* Footer hint */}
            <div className="mt-auto pt-4 border-t border-slate-200 dark:border-gray-800">
              <div className="flex items-center justify-between text-sm text-slate-500 dark:text-gray-500">
                <span>Click to view details</span>
                <ChevronRight className="w-4 h-4" />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* BACK SIDE */}
        <Card 
          className={`absolute w-full h-full border-2 ${getSafetyColor()}`}
          style={{
            backfaceVisibility: 'hidden',
            WebkitBackfaceVisibility: 'hidden',
            transform: 'rotateY(180deg)',
          }}
        >
          <CardContent className="p-6 h-full flex flex-col overflow-y-auto"
            style={{
              scrollbarWidth: 'thin',
              scrollbarColor: 'rgba(255,255,255,0.2) rgba(0,0,0,0.2)',
            }}
          >
            {/* Back Header */}
            <div className="flex items-center justify-between mb-4">
              <h4 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-1.5">
                <Zap className="w-4 h-4" />
                System Prompt
              </h4>
              <div className="flex items-center gap-1 flex-nowrap">
                {onClone && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={(e) => {
                      e.stopPropagation();
                      onClone(agent);
                    }}
                    className="h-7 w-7 p-0 flex items-center justify-center"
                    title="Clone Agent"
                  >
                    <Copy className="w-3 h-3" />
                  </Button>
                )}
                {onEdit && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={(e) => {
                      e.stopPropagation();
                      onEdit(agent);
                    }}
                    className="h-7 w-7 p-0 flex items-center justify-center"
                    title="Edit Agent"
                  >
                    <Edit className="w-3 h-3" />
                  </Button>
                )}
                {onDelete && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={(e) => {
                      e.stopPropagation();
                      onDelete(agent);
                    }}
                    className="h-7 w-7 p-0 flex items-center justify-center text-red-600 hover:text-red-700 hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-950/30 border-red-200 dark:border-red-800 hover:border-red-400 dark:hover:border-red-600"
                    title="Delete Agent"
                  >
                    <Trash2 className="w-3 h-3" />
                  </Button>
                )}
              </div>
            </div>

            {/* Prompt Preview */}
            <div className="bg-slate-100 dark:bg-black/40 rounded-lg p-4 border border-slate-200 dark:border-gray-800">
              <pre
                className="text-xs text-slate-700 dark:text-gray-300 whitespace-pre-wrap font-mono max-h-64 overflow-y-auto"
                style={{
                  scrollbarWidth: 'thin',
                  scrollbarColor: 'rgba(255,255,255,0.2) rgba(0,0,0,0.2)',
                }}
              >
                {agent.system_prompt || 'No system prompt available'}
              </pre>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
