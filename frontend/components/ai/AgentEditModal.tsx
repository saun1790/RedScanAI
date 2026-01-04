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
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    system_prompt: '',
    capabilities: [] as string[],
    limitations: [] as string[],
  });

  // Initialize form data when agent changes
  useEffect(() => {
    if (agent) {
      setFormData({
        name: agent.name || '',
        description: agent.description || '',
        system_prompt: agent.system_prompt || '',
        capabilities: agent.capabilities || [],
        limitations: agent.limitations || [],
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

      if (!formData.system_prompt.trim()) {
        toast.error('Validation error: System prompt is required');
        return;
      }

      await onSave(formData);

      toast.success('Agent updated successfully');

      onClose();
    } catch (error: any) {
      toast.error(error.message || 'Failed to update agent');
    } finally {
      setIsSaving(false);
    }
  };

  const handleAddCapability = () => {
    setFormData((prev) => ({
      ...prev,
      capabilities: [...prev.capabilities, ''],
    }));
  };

  const handleUpdateCapability = (index: number, value: string) => {
    setFormData((prev) => {
      const newCapabilities = [...prev.capabilities];
      newCapabilities[index] = value;
      return { ...prev, capabilities: newCapabilities };
    });
  };

  const handleRemoveCapability = (index: number) => {
    setFormData((prev) => ({
      ...prev,
      capabilities: prev.capabilities.filter((_, i) => i !== index),
    }));
  };

  const handleAddLimitation = () => {
    setFormData((prev) => ({
      ...prev,
      limitations: [...prev.limitations, ''],
    }));
  };

  const handleUpdateLimitation = (index: number, value: string) => {
    setFormData((prev) => {
      const newLimitations = [...prev.limitations];
      newLimitations[index] = value;
      return { ...prev, limitations: newLimitations };
    });
  };

  const handleRemoveLimitation = (index: number) => {
    setFormData((prev) => ({
      ...prev,
      limitations: prev.limitations.filter((_, i) => i !== index),
    }));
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
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="basic">Basic</TabsTrigger>
              <TabsTrigger value="prompt">System Prompt</TabsTrigger>
              <TabsTrigger value="features">Features</TabsTrigger>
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
              <div className="space-y-2">
                <Label htmlFor="system_prompt">System Prompt</Label>
                <Textarea
                  id="system_prompt"
                  value={formData.system_prompt}
                  onChange={(e) =>
                    setFormData({ ...formData, system_prompt: e.target.value })
                  }
                  placeholder="Enter the complete system prompt..."
                  rows={20}
                  className="bg-gray-800 border-gray-700 font-mono text-sm"
                />
                <p className="text-xs text-gray-500">
                  {formData.system_prompt.length} characters
                </p>
              </div>
            </TabsContent>

            {/* Features Tab */}
            <TabsContent value="features" className="space-y-6">
              {/* Capabilities */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <Label>Capabilities</Label>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={handleAddCapability}
                  >
                    + Add
                  </Button>
                </div>
                <div className="space-y-2">
                  {formData.capabilities.map((cap, idx) => (
                    <div key={idx} className="flex items-center gap-2">
                      <Input
                        value={cap}
                        onChange={(e) =>
                          handleUpdateCapability(idx, e.target.value)
                        }
                        placeholder="E.g.: Complete reconnaissance"
                        className="bg-gray-800 border-gray-700 flex-1"
                      />
                      <Button
                        type="button"
                        size="icon"
                        variant="ghost"
                        onClick={() => handleRemoveCapability(idx)}
                      >
                        <X className="w-4 h-4" />
                      </Button>
                    </div>
                  ))}
                  {formData.capabilities.length === 0 && (
                    <p className="text-sm text-gray-500 italic">
                      No capabilities defined
                    </p>
                  )}
                </div>
              </div>

              {/* Limitations */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <Label>Limitations</Label>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={handleAddLimitation}
                  >
                    + Add
                  </Button>
                </div>
                <div className="space-y-2">
                  {formData.limitations.map((lim, idx) => (
                    <div key={idx} className="flex items-center gap-2">
                      <Input
                        value={lim}
                        onChange={(e) =>
                          handleUpdateLimitation(idx, e.target.value)
                        }
                        placeholder="E.g.: No destructive commands"
                        className="bg-gray-800 border-gray-700 flex-1"
                      />
                      <Button
                        type="button"
                        size="icon"
                        variant="ghost"
                        onClick={() => handleRemoveLimitation(idx)}
                      >
                        <X className="w-4 h-4" />
                      </Button>
                    </div>
                  ))}
                  {formData.limitations.length === 0 && (
                    <p className="text-sm text-gray-500 italic">
                      No limitations defined
                    </p>
                  )}
                </div>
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
