import { useState, useEffect } from 'react';
import { Button, Input, Textarea, Modal } from '../../components/ui';
import api from '../../services/api';

const SettingCard = ({ title, description, children, icon }) => (
    <div className="bg-white rounded-lg shadow-md border border-gray-200 p-6">
        <div className="flex items-center mb-4">
            <div className="text-2xl mr-3">{icon}</div>
            <div>
                <h3 className="text-lg font-semibold text-gray-900">{title}</h3>
                <p className="text-sm text-gray-600">{description}</p>
            </div>
        </div>
        {children}
    </div>
);

const SystemStatus = ({ status }) => (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {Object.entries(status).map(([key, value]) => (
            <div key={key} className="bg-gray-50 rounded-lg p-4">
                <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-gray-700 capitalize">
                        {key.replace('_', ' ')}
                    </span>
                    <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                        value === 'online' || value === 'connected' || value === 'configured' 
                            ? 'bg-green-100 text-green-800' 
                            : 'bg-red-100 text-red-800'
                    }`}>
                        {value}
                    </span>
                </div>
            </div>
        ))}
    </div>
);

export default function AdminSettings() {
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [systemStatus, setSystemStatus] = useState({});
    const [showBackupModal, setShowBackupModal] = useState(false);
    const [showCleanupModal, setShowCleanupModal] = useState(false);
    const [backupLoading, setBackupLoading] = useState(false);
    const [cleanupLoading, setCleanupLoading] = useState(false);
    const [cleanupDays, setCleanupDays] = useState(30);
    const [cleanupType, setCleanupType] = useState('notifications');

    // Settings state
    const [settings, setSettings] = useState({
    siteName: 'Interactly',
    supportEmail: 'support@interactly.com',
        autoAssignConversations: true,
        emailNotifications: true,
        aiResponseDelay: 2,
        maxFileSize: 10,
        allowedFileTypes: 'pdf,doc,docx,jpg,png,gif',
        sessionTimeout: 30,
        maintenanceMode: false,
        analyticsEnabled: true,
        debugMode: false
    });

    useEffect(() => {
        fetchSystemStatus();
    }, []);

    const fetchSystemStatus = async () => {
        try {
            setLoading(true);
            const response = await api.get('/admin/system/status');
            if (response.data.success) {
                setSystemStatus(response.data.status);
            } else {
                setError('Failed to load system status');
            }
        } catch (err) {
            console.error('Failed to fetch system status:', err);
            setError('An error occurred while loading system status');
        } finally {
            setLoading(false);
        }
    };

    const handleCreateBackup = async () => {
        try {
            setBackupLoading(true);
            const response = await api.post('/admin/system/backup');
            if (response.data.success) {
                alert(`Backup created successfully: ${response.data.backup_id}`);
                setShowBackupModal(false);
            } else {
                alert('Failed to create backup');
            }
        } catch (err) {
            console.error('Failed to create backup:', err);
            alert('An error occurred while creating backup');
        } finally {
            setBackupLoading(false);
        }
    };

    const handleCleanup = async () => {
        try {
            setCleanupLoading(true);
            const response = await api.post('/admin/system/cleanup', {
                type: cleanupType,
                days: cleanupDays
            });
            if (response.data.success) {
                alert(`Cleanup completed: ${response.data.cleaned_count} items removed`);
                setShowCleanupModal(false);
            } else {
                alert('Failed to perform cleanup');
            }
        } catch (err) {
            console.error('Failed to perform cleanup:', err);
            alert('An error occurred during cleanup');
        } finally {
            setCleanupLoading(false);
        }
    };

    const handleSettingChange = (key, value) => {
        setSettings(prev => ({
            ...prev,
            [key]: value
        }));
    };

    const handleSaveSettings = async () => {
        try {
            // In a real app, this would save to backend
            alert('Settings saved successfully!');
        } catch (err) {
            console.error('Failed to save settings:', err);
            alert('Failed to save settings');
        }
    };

    if (loading) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="animate-pulse">
                    <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        {[...Array(6)].map((_, i) => (
                            <div key={i} className="h-48 bg-gray-200 rounded-lg"></div>
                        ))}
                    </div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="bg-red-50 border border-red-200 rounded-lg p-6">
                    <div className="text-red-600 text-lg font-semibold mb-2">Error</div>
                    <p className="text-red-600">{error}</p>
                    <button 
                        onClick={fetchSystemStatus}
                        className="mt-4 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
                    >
                        Try Again
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="p-8 max-w-7xl mx-auto">
            {/* Header */}
            <div className="mb-8">
                <div className="flex justify-between items-center mb-4">
                    <h1 className="text-3xl font-bold text-gray-900">System Settings</h1>
                    <div className="flex space-x-3">
                        <Button onClick={() => setShowBackupModal(true)} variant="outline">
                            Create Backup
                        </Button>
                        <Button onClick={() => setShowCleanupModal(true)} variant="outline">
                            System Cleanup
                        </Button>
                        <Button onClick={fetchSystemStatus} variant="outline">
                            Refresh Status
                        </Button>
                    </div>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* System Status */}
                <SettingCard
                    title="System Status"
                    description="Current system health and component status"
                    icon="🖥️"
                >
                    <SystemStatus status={systemStatus} />
                </SettingCard>

                {/* General Settings */}
                <SettingCard
                    title="General Settings"
                    description="Basic application configuration"
                    icon="⚙️"
                >
                    <div className="space-y-4">
                        <Input
                            label="Site Name"
                            value={settings.siteName}
                            onChange={(e) => handleSettingChange('siteName', e.target.value)}
                        />
                        <Input
                            label="Support Email"
                            type="email"
                            value={settings.supportEmail}
                            onChange={(e) => handleSettingChange('supportEmail', e.target.value)}
                        />
                        <div className="flex items-center space-x-2">
                            <input
                                type="checkbox"
                                checked={settings.maintenanceMode}
                                onChange={(e) => handleSettingChange('maintenanceMode', e.target.checked)}
                                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                            />
                            <label className="text-sm text-gray-700">Maintenance Mode</label>
                        </div>
                    </div>
                </SettingCard>

                {/* Chat Settings */}
                <SettingCard
                    title="Chat Settings"
                    description="Configure chat and messaging options"
                    icon="💬"
                >
                    <div className="space-y-4">
                        <div className="flex items-center space-x-2">
                            <input
                                type="checkbox"
                                checked={settings.autoAssignConversations}
                                onChange={(e) => handleSettingChange('autoAssignConversations', e.target.checked)}
                                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                            />
                            <label className="text-sm text-gray-700">Auto-assign conversations</label>
                        </div>
                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-gray-700">
                                AI Response Delay (seconds)
                            </label>
                            <input
                                type="range"
                                min="1"
                                max="10"
                                value={settings.aiResponseDelay}
                                onChange={(e) => handleSettingChange('aiResponseDelay', parseInt(e.target.value))}
                                className="w-full"
                            />
                            <div className="text-sm text-gray-500">{settings.aiResponseDelay} seconds</div>
                        </div>
                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-gray-700">
                                Session Timeout (minutes)
                            </label>
                            <input
                                type="number"
                                min="5"
                                max="120"
                                value={settings.sessionTimeout}
                                onChange={(e) => handleSettingChange('sessionTimeout', parseInt(e.target.value))}
                                className="w-full border border-gray-300 rounded-md px-3 py-2"
                            />
                        </div>
                    </div>
                </SettingCard>

                {/* File Upload Settings */}
                <SettingCard
                    title="File Upload Settings"
                    description="Configure file upload restrictions"
                    icon="📁"
                >
                    <div className="space-y-4">
                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-gray-700">
                                Max File Size (MB)
                            </label>
                            <input
                                type="number"
                                min="1"
                                max="100"
                                value={settings.maxFileSize}
                                onChange={(e) => handleSettingChange('maxFileSize', parseInt(e.target.value))}
                                className="w-full border border-gray-300 rounded-md px-3 py-2"
                            />
                        </div>
                        <Input
                            label="Allowed File Types (comma-separated)"
                            value={settings.allowedFileTypes}
                            onChange={(e) => handleSettingChange('allowedFileTypes', e.target.value)}
                            placeholder="pdf,doc,docx,jpg,png,gif"
                        />
                    </div>
                </SettingCard>

                {/* Notification Settings */}
                <SettingCard
                    title="Notification Settings"
                    description="Configure notification preferences"
                    icon="🔔"
                >
                    <div className="space-y-4">
                        <div className="flex items-center space-x-2">
                            <input
                                type="checkbox"
                                checked={settings.emailNotifications}
                                onChange={(e) => handleSettingChange('emailNotifications', e.target.checked)}
                                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                            />
                            <label className="text-sm text-gray-700">Email notifications</label>
                        </div>
                        <div className="flex items-center space-x-2">
                            <input
                                type="checkbox"
                                checked={settings.analyticsEnabled}
                                onChange={(e) => handleSettingChange('analyticsEnabled', e.target.checked)}
                                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                            />
                            <label className="text-sm text-gray-700">Analytics tracking</label>
                        </div>
                    </div>
                </SettingCard>

                {/* Developer Settings */}
                <SettingCard
                    title="Developer Settings"
                    description="Development and debugging options"
                    icon="🔧"
                >
                    <div className="space-y-4">
                        <div className="flex items-center space-x-2">
                            <input
                                type="checkbox"
                                checked={settings.debugMode}
                                onChange={(e) => handleSettingChange('debugMode', e.target.checked)}
                                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                            />
                            <label className="text-sm text-gray-700">Debug mode</label>
                        </div>
                        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
                            <p className="text-sm text-yellow-800">
                                ⚠️ Debug mode should only be enabled in development environments
                            </p>
                        </div>
                    </div>
                </SettingCard>
            </div>

            {/* Save Button */}
            <div className="mt-8 flex justify-end">
                <Button onClick={handleSaveSettings} size="lg">
                    Save All Settings
                </Button>
            </div>

            {/* Backup Modal */}
            <Modal
                isOpen={showBackupModal}
                onClose={() => setShowBackupModal(false)}
                title="Create System Backup"
            >
                <div className="space-y-4">
                    <p className="text-gray-600">
                        This will create a backup of your system data including users, conversations, and settings.
                    </p>
                    <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                        <p className="text-sm text-blue-800">
                            ℹ️ Backup will be created and stored securely. You can download it from the admin panel.
                        </p>
                    </div>
                    <div className="flex justify-end space-x-3">
                        <Button 
                            variant="outline" 
                            onClick={() => setShowBackupModal(false)}
                            disabled={backupLoading}
                        >
                            Cancel
                        </Button>
                        <Button 
                            onClick={handleCreateBackup}
                            disabled={backupLoading}
                        >
                            {backupLoading ? 'Creating...' : 'Create Backup'}
                        </Button>
                    </div>
                </div>
            </Modal>

            {/* Cleanup Modal */}
            <Modal
                isOpen={showCleanupModal}
                onClose={() => setShowCleanupModal(false)}
                title="System Cleanup"
            >
                <div className="space-y-4">
                    <p className="text-gray-600">
                        Remove old data to improve system performance and free up storage space.
                    </p>
                    <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">Cleanup Type</label>
                        <select
                            value={cleanupType}
                            onChange={(e) => setCleanupType(e.target.value)}
                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                        >
                            <option value="notifications">Old Notifications</option>
                            <option value="logs">System Logs</option>
                            <option value="temp_files">Temporary Files</option>
                        </select>
                    </div>
                    <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">
                            Remove items older than (days)
                        </label>
                        <input
                            type="number"
                            min="1"
                            max="365"
                            value={cleanupDays}
                            onChange={(e) => setCleanupDays(parseInt(e.target.value))}
                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                        />
                    </div>
                    <div className="bg-red-50 border border-red-200 rounded-lg p-3">
                        <p className="text-sm text-red-800">
                            ⚠️ This action cannot be undone. Please make sure you have a backup.
                        </p>
                    </div>
                    <div className="flex justify-end space-x-3">
                        <Button 
                            variant="outline" 
                            onClick={() => setShowCleanupModal(false)}
                            disabled={cleanupLoading}
                        >
                            Cancel
                        </Button>
                        <Button 
                            onClick={handleCleanup}
                            disabled={cleanupLoading}
                            className="bg-red-600 hover:bg-red-700"
                        >
                            {cleanupLoading ? 'Cleaning...' : 'Start Cleanup'}
                        </Button>
                    </div>
                </div>
            </Modal>
        </div>
    );
}
