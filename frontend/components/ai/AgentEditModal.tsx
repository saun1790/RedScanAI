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
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Save, X, AlertCircle, Code } from 'lucide-react';
import { toast } from 'sonner';

interface AgentEditModalProps {
  agent: any;
  isOpen: boolean;
  onClose: () => void;
  onSave: (updatedAgent: any) => Promise<void>;
}

export default function AgentEditModal({
  agent,
  isOpen,
  onClose,
  onSave,
}: AgentEditModalProps) {
  const [isSaving, setIsSaving] = useState(false);
  const [editablePrompt, setEditablePrompt] = useState('');
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    system_prompt: '',
  });

  // Split system prompt into editable and read-only parts
  const splitSystemPrompt = (prompt: string) => {
    const markers = ['RESPONSE FORMAT:', 'OUTPUT FORMAT:'];

    for (const marker of markers) {
      const index = prompt.indexOf(marker);
      if (index !== -1) {
        return {
          editable: prompt.substring(0, index).trim(),
          readOnly: prompt.substring(index).trim(),
          hasFormat: true
        };
      }
    }

    return {
      editable: prompt,
      readOnly: '',
      hasFormat: false
    };
  };

  const promptParts = splitSystemPrompt(formData.system_prompt);

  // Initialize form data when agent changes
  useEffect(() => {
    if (agent) {
      const parts = splitSystemPrompt(agent.system_prompt || '');
      setEditablePrompt(parts.editable);
      setFormData({
        name: agent.name || '',
        description: agent.description || '',
        system_prompt: agent.system_prompt || '',
      });
    }
  }, [agent]);

  const handleSave = async () => {
    try {
      setIsSaving(true);

      // Validate
      if (!formData.name.trim()) {
        toast.error('Validation error: Agent name is required');
        return;
      }

      if (!editablePrompt.trim()) {
        toast.error('Validation error: System prompt is required');
        return;
      }

      // Combine editable and read-only parts
      const combinedPrompt = promptParts.hasFormat
        ? `${editablePrompt}\n\n${promptParts.readOnly}`
        : editablePrompt;

      const dataToSave = {
        ...formData,
        system_prompt: combinedPrompt
      };

      await onSave(dataToSave);

      toast.success('Agent updated successfully');

      onClose();
    } catch (error: any) {
      toast.error(error.message || 'Failed to update agent');
    } finally {
      setIsSaving(false);
    }
  };

  if (!agent) return null;

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto bg-gray-900 border-gray-800">
        <DialogHeader>
          <DialogTitle className="text-2xl flex items-center gap-3">
            <Code className="w-6 h-6" />
            Edit Agent: {agent.name}
          </DialogTitle>
          <DialogDescription>
            Modify the AI agent configuration
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Warning */}
          <div className="flex items-start gap-3 p-4 bg-yellow-500/10 border border-yellow-500/20 rounded-lg">
            <AlertCircle className="w-5 h-5 text-yellow-400 flex-shrink-0 mt-0.5" />
            <div className="text-sm text-yellow-200">
              <p className="font-semibold mb-1">Warning</p>
              <p>
                Changes will affect new scans using this agent. Scans in
                progress will not be affected.
              </p>
            </div>
          </div>

          <Tabs defaultValue="basic" className="w-full">
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="basic">Basic</TabsTrigger>
              <TabsTrigger value="prompt">System Prompt</TabsTrigger>
            </TabsList>

            {/* Basic Tab */}
            <TabsContent value="basic" className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name">Agent Name</Label>
                <Input
                  id="name"
                  value={formData.name}
                  onChange={(e) =>
                    setFormData({ ...formData, name: e.target.value })
                  }
                  placeholder="E.g.: Passive Reconnaissance Agent"
                  className="bg-gray-800 border-gray-700"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="description">Description</Label>
                <Textarea
                  id="description"
                  value={formData.description}
                  onChange={(e) =>
                    setFormData({ ...formData, description: e.target.value })
                  }
                  placeholder="Describe the purpose and approach of the agent..."
                  rows={4}
                  className="bg-gray-800 border-gray-700"
                />
              </div>

              <div className="flex items-center gap-4">
                <Badge variant="outline" className="capitalize">
                  {agent.type}
                </Badge>
                <Badge variant="outline" className="capitalize">
                  Safety: {agent.safety_level}
                </Badge>
                <Badge variant="outline">v{agent.version}</Badge>
              </div>
            </TabsContent>

            {/* Prompt Tab */}
            <TabsContent value="prompt" className="space-y-4">
              {/* Editable Part */}
              <div className="space-y-2">
                <Label htmlFor="editable_prompt">
                  System Prompt (Editable)
                </Label>
                <Textarea
                  id="editable_prompt"
                  value={editablePrompt}
                  onChange={(e) => setEditablePrompt(e.target.value)}
                  placeholder="Enter the agent instructions..."
                  rows={15}
                  className="bg-gray-800 border-gray-700 font-mono text-sm"
                />
                <p className="text-xs text-gray-500">
                  {editablePrompt.length} characters
                </p>
              </div>

              {/* Read-Only JSON Format Part */}
              {promptParts.hasFormat && (
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <Label htmlFor="readonly_prompt" className="text-yellow-400">
                      JSON Response Format (Read-Only)
                    </Label>
                    <Badge variant="outline" className="text-yellow-400 border-yellow-400">
                      Protected
                    </Badge>
                  </div>
                  <div className="p-4 bg-gray-900/50 border border-yellow-500/30 rounded-lg">
                    <p className="text-xs text-yellow-300 mb-2 flex items-center gap-2">
                      <AlertCircle className="w-4 h-4" />
                      This section cannot be modified. The JSON format is required by the backend.
                    </p>
                    <Textarea
                      id="readonly_prompt"
                      value={promptParts.readOnly}
                      readOnly
                      disabled
                      rows={12}
                      className="bg-gray-950 border-gray-800 font-mono text-sm text-gray-400 cursor-not-allowed opacity-75"
                    />
                  </div>
                </div>
              )}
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
                Saving...
              </>
            ) : (
              <>
                <Save className="w-4 h-4" />
                Save Changes
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
