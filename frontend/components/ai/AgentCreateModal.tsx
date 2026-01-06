'use client';

import React, { useState, useEffect } from 'react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Save, X, Plus, Info } from 'lucide-react';
import { toast } from 'sonner';

interface AgentCreateModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSave: (agentData: any) => Promise<void>;
  cloneData?: any;
}

export default function AgentCreateModal({
  isOpen,
  onClose,
  onSave,
  cloneData,
}: AgentCreateModalProps) {
  const [isSaving, setIsSaving] = useState(false);
  const [formData, setFormData] = useState({
    id: '',
    name: '',
    description: '',
    type: 'custom',
    safety_level: 'passive',
    system_prompt: '',
  });

  // Auto-generate ID from name
  const generateIdFromName = (name: string) => {
    if (!name.trim()) return '';

    return name
      .toLowerCase()
      .trim()
      .replace(/[^a-z0-9\s-]/g, '') // Remove special chars
      .replace(/\s+/g, '-') // Replace spaces with hyphens
      .replace(/-+/g, '-') // Remove consecutive hyphens
      .substring(0, 50) + '-v1'; // Limit length and add version
  };

  // Update ID when name changes
  const handleNameChange = (name: string) => {
    setFormData({
      ...formData,
      name,
      id: generateIdFromName(name),
    });
  };

  // Initialize form with clone data if provided
  useEffect(() => {
    if (cloneData && isOpen) {
      const cloneName = `${cloneData.name} (Copy)`;
      setFormData({
        id: generateIdFromName(cloneName),
        name: cloneName,
        description: cloneData.description || '',
        type: cloneData.type || 'custom',
        safety_level: cloneData.safety_level || 'passive',
        system_prompt: cloneData.system_prompt || '',
      });
    } else if (!cloneData && isOpen) {
      // Reset form when opening without clone data
      setFormData({
        id: '',
        name: '',
        description: '',
        type: 'custom',
        safety_level: 'passive',
        system_prompt: '',
      });
    }
  }, [cloneData, isOpen]);

  const handleSave = async () => {
    try {
      setIsSaving(true);

      // Validate required fields
      if (!formData.id.trim()) {
        toast.error('Validation error', { description: 'Agent ID is required' });
        return;
      }

      if (!formData.name.trim()) {
        toast.error('Validation error', { description: 'Agent name is required' });
        return;
      }

      if (!formData.system_prompt.trim()) {
        toast.error('Validation error', { description: 'System prompt is required' });
        return;
      }

      // Validate ID format (only alphanumeric, hyphens, and underscores)
      if (!/^[a-zA-Z0-9-_]+$/.test(formData.id)) {
        toast.error('Validation error', {
          description: 'Agent ID can only contain letters, numbers, hyphens, and underscores',
        });
        return;
      }

      await onSave(formData);

      toast.success(cloneData ? 'Agent cloned successfully' : 'Agent created successfully', {
        description: cloneData
          ? `${formData.name} has been cloned from ${cloneData.name}`
          : `${formData.name} has been created`,
      });

      // Reset form
      setFormData({
        id: '',
        name: '',
        description: '',
        type: 'custom',
        safety_level: 'passive',
        system_prompt: '',
      });

      onClose();
    } catch (error: any) {
      toast.error(cloneData ? 'Clone failed' : 'Creation failed', {
        description: error.message || `Failed to ${cloneData ? 'clone' : 'create'} agent`,
      });
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto bg-gray-900 border-gray-800">
        <DialogHeader>
          <DialogTitle className="text-2xl flex items-center gap-3">
            <Plus className="w-6 h-6" />
            {cloneData ? 'Clone AI Agent' : 'Create New AI Agent'}
          </DialogTitle>
          <DialogDescription>
            {cloneData
              ? 'Cloning agent - you can modify any field before saving'
              : 'Configure a new AI security agent for vulnerability testing'
            }
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Clone Info Card */}
          {cloneData && (
            <div className="flex items-start gap-3 p-4 bg-purple-500/10 border border-purple-500/20 rounded-lg">
              <Info className="w-5 h-5 text-purple-400 flex-shrink-0 mt-0.5" />
              <div className="text-sm text-purple-200">
                <p className="font-semibold mb-1">Cloning from: {cloneData.name}</p>
                <p>
                  All settings have been copied. You can modify the name and any other field
                  before saving. The ID will be generated automatically from the new name.
                </p>
              </div>
            </div>
          )}

          {/* Info Card */}
          {!cloneData && (
            <div className="flex items-start gap-3 p-4 bg-blue-500/10 border border-blue-500/20 rounded-lg">
              <Info className="w-5 h-5 text-blue-400 flex-shrink-0 mt-0.5" />
              <div className="text-sm text-blue-200">
                <p className="font-semibold mb-1">Auto-Protected JSON Format</p>
                <p>
                  The system will automatically add the required JSON response format to your
                  system prompt. You only need to write the agent's instructions and behavior.
                </p>
              </div>
            </div>
          )}

          <Tabs defaultValue="basic" className="w-full">
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="basic">Basic Info</TabsTrigger>
              <TabsTrigger value="prompt">System Prompt</TabsTrigger>
            </TabsList>

            {/* Basic Tab */}
            <TabsContent value="basic" className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name">
                  Agent Name <span className="text-red-400">*</span>
                </Label>
                <Input
                  id="name"
                  value={formData.name}
                  onChange={(e) => handleNameChange(e.target.value)}
                  placeholder="E.g.: Custom Security Scanner"
                  className="bg-gray-800 border-gray-700"
                />
                <p className="text-xs text-gray-500">
                  The agent ID will be generated automatically from this name
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="id">
                  Agent ID (Auto-generated)
                </Label>
                <Input
                  id="id"
                  value={formData.id}
                  readOnly
                  disabled
                  placeholder="Will be generated from name..."
                  className="bg-gray-950 border-gray-800 text-gray-500 cursor-not-allowed"
                />
                <p className="text-xs text-gray-600">
                  This ID is generated automatically and cannot be modified
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="description">
                  Description <span className="text-red-400">*</span>
                </Label>
                <Textarea
                  id="description"
                  value={formData.description}
                  onChange={(e) =>
                    setFormData({ ...formData, description: e.target.value })
                  }
                  placeholder="Describe the purpose and approach of this agent..."
                  rows={3}
                  className="bg-gray-800 border-gray-700"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="type">Agent Type</Label>
                  <Select
                    value={formData.type}
                    onValueChange={(value) =>
                      setFormData({ ...formData, type: value })
                    }
                  >
                    <SelectTrigger className="bg-gray-800 border-gray-700">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="passive">Passive</SelectItem>
                      <SelectItem value="active">Active</SelectItem>
                      <SelectItem value="reconnaissance">Reconnaissance</SelectItem>
                      <SelectItem value="custom">Custom</SelectItem>
                    </SelectContent>
                  </Select>
                  <p className="text-xs text-gray-500">
                    Determines the agent's behavior and allowed operations
                  </p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="safety_level">Safety Level</Label>
                  <Select
                    value={formData.safety_level}
                    onValueChange={(value) =>
                      setFormData({ ...formData, safety_level: value })
                    }
                  >
                    <SelectTrigger className="bg-gray-800 border-gray-700">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="passive">Passive (Zero Risk)</SelectItem>
                      <SelectItem value="active">Active (Moderate Risk)</SelectItem>
                    </SelectContent>
                  </Select>
                  <p className="text-xs text-gray-500">
                    Controls the risk level of operations
                  </p>
                </div>
              </div>

              {/* Tags Info */}
              <div className="p-3 bg-purple-500/10 border border-purple-500/20 rounded-lg">
                <div className="flex items-start gap-2">
                  <Info className="w-4 h-4 text-purple-400 flex-shrink-0 mt-0.5" />
                  <div className="text-xs text-purple-200">
                    <p className="font-semibold mb-1">Visual Tags</p>
                    <p>
                      Feature tags are auto-generated based on the agent type and safety level.
                      They help you quickly identify what each agent does at a glance.
                    </p>
                  </div>
                </div>
              </div>
            </TabsContent>

            {/* Prompt Tab */}
            <TabsContent value="prompt" className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="system_prompt">
                  System Prompt <span className="text-red-400">*</span>
                </Label>
                <Textarea
                  id="system_prompt"
                  value={formData.system_prompt}
                  onChange={(e) =>
                    setFormData({ ...formData, system_prompt: e.target.value })
                  }
                  placeholder="Enter the agent's instructions, behavior, and rules...

Example:
You are a security testing agent specialized in...

CORE PRINCIPLES:
- Rule 1
- Rule 2

YOUR CAPABILITIES:
- Capability 1
- Capability 2

FORBIDDEN OPERATIONS:
- Operation 1
- Operation 2"
                  rows={12}
                  className="bg-gray-800 border-gray-700 font-mono text-sm"
                />
                <p className="text-xs text-gray-500">
                  {formData.system_prompt.length} characters
                </p>
              </div>

              {/* Protected JSON Preview */}
              <div className="p-4 bg-green-500/10 border border-green-500/20 rounded-lg">
                <div className="flex items-start gap-2 mb-2">
                  <Info className="w-4 h-4 text-green-400 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="text-sm font-semibold text-green-400">
                      Auto-Protected JSON Format
                    </p>
                    <p className="text-xs text-green-300 mt-1">
                      This format will be automatically appended to your prompt (read-only)
                    </p>
                  </div>
                </div>
                <pre className="text-xs text-green-200 bg-black/30 p-3 rounded mt-2 overflow-x-auto">
{`RESPONSE FORMAT:
Provide results in JSON:
{
  "analysis": "Detailed analysis of the finding",
  "is_vulnerable": true/false,
  "confidence": 0.0-1.0,
  "evidence": "Proof of vulnerability",
  "next_action": "continue|manual_verify|stop",
  "next_command": "Next command to execute",
  "manual_verification_steps": ["Steps..."],
  "is_false_positive": true/false
}`}
                </pre>
              </div>
            </TabsContent>
          </Tabs>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={isSaving}>
            Cancel
          </Button>
          <Button onClick={handleSave} disabled={isSaving} className="gap-2">
            {isSaving ? (
              <>
                <div className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                {cloneData ? 'Cloning...' : 'Creating...'}
              </>
            ) : (
              <>
                <Save className="w-4 h-4" />
                {cloneData ? 'Clone Agent' : 'Create Agent'}
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
