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
  Zap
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
  onEdit: (agent: any) => void;
}

export default function AgentCard({ agent, onEdit }: AgentCardProps) {
  const [isFlipped, setIsFlipped] = useState(false);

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
        return 'bg-blue-500/10 text-blue-400 border-blue-500/20';
      case 'active':
        return 'bg-orange-500/10 text-orange-400 border-orange-500/20';
      case 'critical':
        return 'bg-red-500/10 text-red-400 border-red-500/20';
      default:
        return 'bg-gray-500/10 text-gray-400 border-gray-500/20';
    }
  };

  const getTypeIcon = () => {
    if (agent.type === 'passive') return '👁️';
    if (agent.type === 'active') return '⚡';
    if (agent.type === 'custom') return '🎯';
    return '🤖';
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
              <Badge variant="outline" className="text-xs">
                v{agent.version}
              </Badge>
            </div>

            {/* Title */}
            <h3 className="text-xl font-bold mb-2 text-white">
              {agent.name}
            </h3>

            {/* Description */}
            <p className="text-sm text-gray-400 mb-4 line-clamp-3">
              {agent.description}
            </p>

            {/* Badges */}
            <div className="flex flex-wrap gap-2 mb-4">
              <Badge className={`${getSafetyColor()} capitalize`}>
                {agent.safety_level}
              </Badge>
              <Badge variant="outline" className="capitalize">
                {agent.type}
              </Badge>
            </div>

            {/* Footer hint */}
            <div className="mt-auto pt-4 border-t border-gray-800">
              <div className="flex items-center justify-between text-sm text-gray-500">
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
              <h4 className="text-lg font-semibold text-white flex items-center gap-2">
                <Zap className="w-5 h-5" />
                System Prompt
              </h4>
              <Button
                size="sm"
                variant="outline"
                onClick={(e) => {
                  e.stopPropagation();
                  onEdit(agent);
                }}
                className="gap-2"
              >
                <Edit className="w-4 h-4" />
                Edit
              </Button>
            </div>

            {/* Prompt Preview */}
            <div className="bg-black/40 rounded-lg p-4 mb-4 border border-gray-800">
              <pre 
                className="text-xs text-gray-300 whitespace-pre-wrap font-mono max-h-32 overflow-y-auto"
                style={{
                  scrollbarWidth: 'thin',
                  scrollbarColor: 'rgba(255,255,255,0.2) rgba(0,0,0,0.2)',
                }}
              >
                {agent.system_prompt ? agent.system_prompt.substring(0, 500) : 'No system prompt available'}
                {agent.system_prompt && agent.system_prompt.length > 500 && '...'}
              </pre>
            </div>

            {/* Capabilities */}
            {agent.capabilities && agent.capabilities.length > 0 && (
              <div className="mb-4">
                <h5 className="text-sm font-semibold text-green-400 mb-2 flex items-center gap-2">
                  <Shield className="w-4 h-4" />
                  Capabilities
                </h5>
                <ul className="text-xs text-gray-400 space-y-1">
                  {agent.capabilities.slice(0, 4).map((cap, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="text-green-400">✓</span>
                      <span>{cap}</span>
                    </li>
                  ))}
                  {agent.capabilities.length > 4 && (
                    <li className="text-gray-500 italic">
                      +{agent.capabilities.length - 4} más...
                    </li>
                  )}
                </ul>
              </div>
            )}

            {/* Limitations */}
            {agent.limitations && agent.limitations.length > 0 && (
              <div>
                <h5 className="text-sm font-semibold text-red-400 mb-2 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4" />
                  Limitations
                </h5>
                <ul className="text-xs text-gray-400 space-y-1">
                  {agent.limitations.slice(0, 3).map((lim, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="text-red-400">✗</span>
                      <span>{lim}</span>
                    </li>
                  ))}
                  {agent.limitations.length > 3 && (
                    <li className="text-gray-500 italic">
                      +{agent.limitations.length - 3} más...
                    </li>
                  )}
                </ul>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
