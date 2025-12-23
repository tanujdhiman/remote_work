import { useState, useEffect } from 'react';
import { Button, Input, Textarea, Modal } from '../../components/ui';
import api from '../../services/api';

const StatusBadge = ({ status }) => {
    const statusStyles = {
        'draft': 'bg-gray-100 text-gray-800',
        'active': 'bg-green-100 text-green-800',
        'paused': 'bg-yellow-100 text-yellow-800',
        'scheduled': 'bg-blue-100 text-blue-800',
        'completed': 'bg-purple-100 text-purple-800',
        'sent': 'bg-indigo-100 text-indigo-800',
        'failed': 'bg-red-100 text-red-800'
    };

    return (
        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${statusStyles[status] || 'bg-gray-100 text-gray-800'}`}>
            {status}
        </span>
    );
};

const TypeBadge = ({ type }) => {
    const typeStyles = {
        'email': { bg: 'bg-blue-100', text: 'text-blue-800', icon: '📧' },
        'whatsapp': { bg: 'bg-green-100', text: 'text-green-800', icon: '📱' },
        'in_app': { bg: 'bg-purple-100', text: 'text-purple-800', icon: '🔔' },
        'push': { bg: 'bg-indigo-100', text: 'text-indigo-800', icon: '🔔' },
        'sms': { bg: 'bg-orange-100', text: 'text-orange-800', icon: '💬' }
    };

    const style = typeStyles[type] || typeStyles.email;

    return (
        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${style.bg} ${style.text}`}>
            {style.icon} {type}
        </span>
    );
};

const UserSelectionModal = ({ isOpen, onClose, onSelect, selectedUsers = [] }) => {
    const [users, setUsers] = useState([]);
    const [loading, setLoading] = useState(false);
    const [searchTerm, setSearchTerm] = useState('');
    const [statusFilter, setStatusFilter] = useState('all');
    const [tempSelectedUsers, setTempSelectedUsers] = useState(selectedUsers);

    useEffect(() => {
        if (isOpen) {
            fetchUsers();
        }
    }, [isOpen]);

    const fetchUsers = async () => {
        try {
            setLoading(true);
            const response = await api.get('/campaigns/users');
            if (response.data.success) {
                setUsers(response.data.users);
            }
        } catch (err) {
            console.error('Failed to fetch users:', err);
        } finally {
            setLoading(false);
        }
    };

    const filteredUsers = users.filter(user => {
        const matchesSearch = searchTerm === '' || 
            user.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
            user.email.toLowerCase().includes(searchTerm.toLowerCase());
        
        const matchesStatus = statusFilter === 'all' || user.status === statusFilter;
        
        return matchesSearch && matchesStatus;
    });

    const handleUserToggle = (userId) => {
        setTempSelectedUsers(prev => 
            prev.includes(userId) 
                ? prev.filter(id => id !== userId)
                : [...prev, userId]
        );
    };

    const handleSelectAll = () => {
        if (tempSelectedUsers.length === filteredUsers.length) {
            setTempSelectedUsers([]);
        } else {
            setTempSelectedUsers(filteredUsers.map(u => u.id));
        }
    };

    const handleConfirm = () => {
        onSelect(tempSelectedUsers);
        onClose();
    };

    return (
        <Modal isOpen={isOpen} onClose={onClose} title="Select Users" size="lg">
            <div className="space-y-4">
                {/* Search and filters */}
                <div className="flex gap-4">
                    <div className="flex-1">
                        <Input
                            placeholder="Search users..."
                            value={searchTerm}
                            onChange={(e) => setSearchTerm(e.target.value)}
                        />
                    </div>
                    <select
                        value={statusFilter}
                        onChange={(e) => setStatusFilter(e.target.value)}
                        className="border border-gray-300 rounded-md px-3 py-2"
                    >
                        <option value="all">All Status</option>
                        <option value="online">Online</option>
                        <option value="offline">Offline</option>
                        <option value="away">Away</option>
                    </select>
                </div>

                {/* Selection controls */}
                <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">
                        {tempSelectedUsers.length} of {filteredUsers.length} users selected
                    </span>
                    <Button
                        variant="outline"
                        size="sm"
                        onClick={handleSelectAll}
                    >
                        {tempSelectedUsers.length === filteredUsers.length ? 'Deselect All' : 'Select All'}
                    </Button>
                </div>

                {/* User list */}
                <div className="max-h-96 overflow-y-auto border border-gray-200 rounded-lg">
                    {loading ? (
                        <div className="p-4 text-center">
                            <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600 mx-auto"></div>
                        </div>
                    ) : (
                        <div className="space-y-1">
                            {filteredUsers.map(user => (
                                <div
                                    key={user.id}
                                    className={`p-3 flex items-center justify-between hover:bg-gray-50 cursor-pointer ${
                                        tempSelectedUsers.includes(user.id) ? 'bg-blue-50' : ''
                                    }`}
                                    onClick={() => handleUserToggle(user.id)}
                                >
                                    <div className="flex items-center space-x-3">
                                        <input
                                            type="checkbox"
                                            checked={tempSelectedUsers.includes(user.id)}
                                            onChange={() => handleUserToggle(user.id)}
                                            className="h-4 w-4 text-blue-600 rounded"
                                        />
                                        <img
                                            src={user.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(user.name)}&background=random`}
                                            alt={user.name}
                                            className="w-8 h-8 rounded-full"
                                        />
                                        <div>
                                            <div className="font-medium text-gray-900">{user.name}</div>
                                            <div className="text-sm text-gray-500">{user.email}</div>
                                        </div>
                                    </div>
                                    <div className="flex items-center space-x-2">
                                        <StatusBadge status={user.status} />
                                        {user.phone && (
                                            <span className="text-xs bg-green-100 text-green-800 px-2 py-1 rounded">
                                                📱 WhatsApp
                                            </span>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Actions */}
                <div className="flex justify-end space-x-3">
                    <Button variant="outline" onClick={onClose}>
                        Cancel
                    </Button>
                    <Button onClick={handleConfirm}>
                        Select {tempSelectedUsers.length} Users
                    </Button>
                </div>
            </div>
        </Modal>
    );
};

const AudiencePreviewModal = ({ isOpen, onClose, audienceConfig }) => {
    const [preview, setPreview] = useState(null);
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (isOpen && audienceConfig) {
            fetchPreview();
        }
    }, [isOpen, audienceConfig]);

    const fetchPreview = async () => {
        try {
            setLoading(true);
            const response = await api.post('/campaigns/audience/preview', audienceConfig);
            if (response.data.success) {
                setPreview(response.data.preview);
            }
        } catch (err) {
            console.error('Failed to fetch preview:', err);
        } finally {
            setLoading(false);
        }
    };

    return (
        <Modal isOpen={isOpen} onClose={onClose} title="Audience Preview" size="lg">
            <div className="space-y-4">
                {loading ? (
                    <div className="p-8 text-center">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                    </div>
                ) : preview ? (
                    <>
                        {/* Stats */}
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                            <div className="bg-blue-50 p-4 rounded-lg text-center">
                                <div className="text-2xl font-bold text-blue-600">{preview.total_users}</div>
                                <div className="text-sm text-gray-600">Total Users</div>
                            </div>
                            <div className="bg-green-50 p-4 rounded-lg text-center">
                                <div className="text-2xl font-bold text-green-600">{preview.breakdown.with_email}</div>
                                <div className="text-sm text-gray-600">With Email</div>
                            </div>
                            <div className="bg-purple-50 p-4 rounded-lg text-center">
                                <div className="text-2xl font-bold text-purple-600">{preview.breakdown.with_phone}</div>
                                <div className="text-sm text-gray-600">With Phone</div>
                            </div>
                            <div className="bg-yellow-50 p-4 rounded-lg text-center">
                                <div className="text-2xl font-bold text-yellow-600">{preview.breakdown.active}</div>
                                <div className="text-sm text-gray-600">Active</div>
                            </div>
                        </div>

                        {/* User preview */}
                        <div>
                            <h3 className="font-medium text-gray-900 mb-2">Sample Users</h3>
                            <div className="space-y-2">
                                {preview.users_preview.map(user => (
                                    <div key={user.id} className="flex items-center justify-between p-3 bg-gray-50 rounded">
                                        <div className="flex items-center space-x-3">
                                            <img
                                                src={user.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(user.name)}&background=random`}
                                                alt={user.name}
                                                className="w-8 h-8 rounded-full"
                                            />
                                            <div>
                                                <div className="font-medium">{user.name}</div>
                                                <div className="text-sm text-gray-500">{user.email}</div>
                                            </div>
                                        </div>
                                        <StatusBadge status={user.status} />
                                    </div>
                                ))}
                            </div>
                            {preview.has_more && (
                                <div className="text-sm text-gray-500 text-center mt-2">
                                    And {preview.total_users - preview.users_preview.length} more users...
                                </div>
                            )}
                        </div>
                    </>
                ) : (
                    <div className="text-center text-gray-500">
                        No preview available
                    </div>
                )}
            </div>
        </Modal>
    );
};

const CampaignForm = ({ campaign, onSubmit, onCancel }) => {
    const [formData, setFormData] = useState({
        name: campaign?.name || '',
        type: campaign?.type || 'email',
        subject: campaign?.subject || '',
        content: campaign?.content || '',
        target_audience: campaign?.target_audience || 'selected_users',
        selected_users: campaign?.selected_users || [],
        audience_filters: campaign?.audience_filters || {},
        tags: campaign?.tags?.join(', ') || '',
        priority: campaign?.priority || 'medium',
        send_immediately: campaign?.send_immediately || false,
        schedule_datetime: campaign?.schedule_datetime || ''
    });

    const [showUserSelection, setShowUserSelection] = useState(false);
    const [showAudiencePreview, setShowAudiencePreview] = useState(false);
    const [users, setUsers] = useState([]);
    const [whatsappStatus, setWhatsappStatus] = useState(null);

    useEffect(() => {
        fetchUsers();
        if (formData.type === 'whatsapp') {
            checkWhatsappStatus();
        }
    }, [formData.type]);

    const fetchUsers = async () => {
        try {
            const response = await api.get('/campaigns/users');
            if (response.data.success) {
                setUsers(response.data.users);
            }
        } catch (err) {
            console.error('Failed to fetch users:', err);
        }
    };

    const checkWhatsappStatus = async () => {
        try {
            const response = await api.get('/campaigns/whatsapp/status');
            if (response.data.success) {
                setWhatsappStatus(response.data.status);
            }
        } catch (err) {
            console.error('Failed to check WhatsApp status:', err);
        }
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        onSubmit({
            ...formData,
            tags: formData.tags.split(',').map(tag => tag.trim()).filter(tag => tag)
        });
    };

    const handleChange = (field, value) => {
        setFormData(prev => ({ ...prev, [field]: value }));
    };

    const handleUserSelection = (selectedUserIds) => {
        setFormData(prev => ({ ...prev, selected_users: selectedUserIds }));
    };

    const getSelectedUsersNames = () => {
        const selectedUsers = users.filter(u => formData.selected_users.includes(u.id));
        return selectedUsers.map(u => u.name).join(', ');
    };

    const getAudienceConfig = () => ({
        target_audience: formData.target_audience,
        selected_users: formData.selected_users,
        audience_filters: formData.audience_filters
    });

    return (
        <>
            <form onSubmit={handleSubmit} className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <Input
                        label="Campaign Name"
                        value={formData.name}
                        onChange={(e) => handleChange('name', e.target.value)}
                        required
                        placeholder="Welcome Series"
                    />

                    <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">Campaign Type</label>
                        <select
                            value={formData.type}
                            onChange={(e) => handleChange('type', e.target.value)}
                            className="w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                        >
                            <option value="email">📧 Email</option>
                            <option value="whatsapp">📱 WhatsApp</option>
                            <option value="in_app">🔔 In-App Notification</option>
                            <option value="push">🔔 Push Notification</option>
                            <option value="sms">💬 SMS</option>
                        </select>
                        {formData.type === 'whatsapp' && whatsappStatus && !whatsappStatus.configured && (
                            <div className="text-sm text-red-600">
                                ⚠️ WhatsApp service is not configured. Please contact your administrator.
                            </div>
                        )}
                    </div>
                </div>

                <Input
                    label="Subject Line"
                    value={formData.subject}
                    onChange={(e) => handleChange('subject', e.target.value)}
                    required
                    placeholder="Welcome to our platform! 🎉"
                />

                <Textarea
                    label="Content"
                    value={formData.content}
                    onChange={(e) => handleChange('content', e.target.value)}
                    required
                    rows={8}
                    placeholder="Hi {{name}}, welcome to our platform! We're excited to have you on board..."
                />

                <div className="space-y-4">
                    <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">Target Audience</label>
                        <select
                            value={formData.target_audience}
                            onChange={(e) => handleChange('target_audience', e.target.value)}
                            className="w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                        >
                            <option value="all_users">All Users</option>
                            <option value="selected_users">Selected Users</option>
                            <option value="new_users">New Users (Last 30 Days)</option>
                            <option value="active_users">Active Users (Last 7 Days)</option>
                            <option value="filtered_users">Filtered Users</option>
                        </select>
                    </div>

                    {formData.target_audience === 'selected_users' && (
                        <div className="space-y-2">
                            <div className="flex items-center justify-between">
                                <label className="block text-sm font-medium text-gray-700">
                                    Selected Users ({formData.selected_users.length})
                                </label>
                                <Button
                                    type="button"
                                    variant="outline"
                                    size="sm"
                                    onClick={() => setShowUserSelection(true)}
                                >
                                    Select Users
                                </Button>
                            </div>
                            {formData.selected_users.length > 0 && (
                                <div className="p-3 bg-gray-50 rounded-lg">
                                    <div className="text-sm text-gray-600">
                                        {getSelectedUsersNames()}
                                    </div>
                                </div>
                            )}
                        </div>
                    )}

                    <div className="flex items-center space-x-4">
                        <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => setShowAudiencePreview(true)}
                        >
                            Preview Audience
                        </Button>
                        <span className="text-sm text-gray-500">
                            See who will receive this campaign
                        </span>
                    </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">Priority</label>
                        <select
                            value={formData.priority}
                            onChange={(e) => handleChange('priority', e.target.value)}
                            className="w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                        >
                            <option value="low">Low</option>
                            <option value="medium">Medium</option>
                            <option value="high">High</option>
                            <option value="urgent">Urgent</option>
                        </select>
                    </div>

                    <div className="space-y-2">
                        <label className="block text-sm font-medium text-gray-700">Send Options</label>
                        <div className="space-y-2">
                            <label className="flex items-center">
                                <input
                                    type="checkbox"
                                    checked={formData.send_immediately}
                                    onChange={(e) => handleChange('send_immediately', e.target.checked)}
                                    className="h-4 w-4 text-blue-600 rounded"
                                />
                                <span className="ml-2 text-sm text-gray-700">Send immediately after saving</span>
                            </label>
                            {!formData.send_immediately && (
                                <Input
                                    type="datetime-local"
                                    value={formData.schedule_datetime}
                                    onChange={(e) => handleChange('schedule_datetime', e.target.value)}
                                    placeholder="Schedule for later"
                                />
                            )}
                        </div>
                    </div>
                </div>

                <Input
                    label="Tags (comma-separated)"
                    value={formData.tags}
                    onChange={(e) => handleChange('tags', e.target.value)}
                    placeholder="welcome, onboarding, automation"
                />

                <div className="bg-gray-50 p-4 rounded-lg">
                    <h4 className="font-medium text-gray-900 mb-2">Available Variables</h4>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-sm text-gray-600">
                        <span>{'{{name}}'}</span>
                        <span>{'{{first_name}}'}</span>
                        <span>{'{{email}}'}</span>
                        <span>{'{{phone}}'}</span>
                        <span>{'{{company}}'}</span>
                    </div>
                </div>

                <div className="flex justify-end space-x-3">
                    <Button type="button" variant="outline" onClick={onCancel}>
                        Cancel
                    </Button>
                    <Button type="submit">
                        {campaign ? 'Update Campaign' : 'Create Campaign'}
                    </Button>
                </div>
            </form>

            <UserSelectionModal
                isOpen={showUserSelection}
                onClose={() => setShowUserSelection(false)}
                onSelect={handleUserSelection}
                selectedUsers={formData.selected_users}
            />

            <AudiencePreviewModal
                isOpen={showAudiencePreview}
                onClose={() => setShowAudiencePreview(false)}
                audienceConfig={getAudienceConfig()}
            />
        </>
    );
};

const CampaignCard = ({ campaign, onEdit, onDelete, onSend, onToggleStatus }) => {
    const getMetrics = () => {
        if (campaign.sent_count === 0) return null;
        
        const openRate = campaign.opened_count > 0 ? ((campaign.opened_count / campaign.sent_count) * 100).toFixed(1) : 0;
        const clickRate = campaign.clicked_count > 0 ? ((campaign.clicked_count / campaign.sent_count) * 100).toFixed(1) : 0;
        
        return { openRate, clickRate };
    };

    const metrics = getMetrics();

    return (
        <div className="bg-white rounded-lg shadow-md border border-gray-200 p-6 hover:shadow-lg transition-shadow">
            <div className="flex items-start justify-between mb-4">
                <div className="flex-1">
                    <div className="flex items-center space-x-2 mb-2">
                        <h3 className="text-lg font-semibold text-gray-900">{campaign.name}</h3>
                        <StatusBadge status={campaign.status} />
                        <TypeBadge type={campaign.type} />
                    </div>
                    <p className="text-sm text-gray-600 mb-3">{campaign.subject}</p>
                    <p className="text-sm text-gray-500 mb-4 line-clamp-2">
                        {campaign.content.substring(0, 100)}...
                    </p>
                    
                    {/* Campaign Stats */}
                    <div className="grid grid-cols-3 gap-4 mb-4">
                        <div className="text-center">
                            <div className="text-lg font-bold text-gray-900">{campaign.sent_count}</div>
                            <div className="text-xs text-gray-500">Sent</div>
                        </div>
                        <div className="text-center">
                            <div className="text-lg font-bold text-green-600">{campaign.opened_count}</div>
                            <div className="text-xs text-gray-500">Opened</div>
                        </div>
                        <div className="text-center">
                            <div className="text-lg font-bold text-blue-600">{campaign.clicked_count}</div>
                            <div className="text-xs text-gray-500">Clicked</div>
                        </div>
                    </div>

                    {/* Metrics */}
                    {metrics && (
                        <div className="flex items-center space-x-4 mb-4">
                            <div className="flex items-center space-x-1">
                                <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                                <span className="text-sm text-gray-600">Open Rate: {metrics.openRate}%</span>
                            </div>
                            <div className="flex items-center space-x-1">
                                <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                                <span className="text-sm text-gray-600">Click Rate: {metrics.clickRate}%</span>
                            </div>
                        </div>
                    )}

                    {/* Target Audience Info */}
                    <div className="mb-3">
                        <div className="text-sm text-gray-600">
                            <span className="font-medium">Target: </span>
                            {campaign.target_audience === 'selected_users' && campaign.selected_users 
                                ? `${campaign.selected_users.length} selected users`
                                : campaign.target_audience?.replace('_', ' ') || 'All users'}
                        </div>
                    </div>

                    {/* Tags */}
                    {campaign.tags && campaign.tags.length > 0 && (
                        <div className="flex flex-wrap gap-1 mb-3">
                            {campaign.tags.map((tag, index) => (
                                <span key={index} className="inline-flex items-center px-2 py-1 rounded-md text-xs font-medium bg-gray-100 text-gray-800">
                                    {tag}
                                </span>
                            ))}
                        </div>
                    )}
                </div>
                
                <div className="ml-4 flex flex-col space-y-2">
                    <Button size="sm" variant="outline" onClick={() => onEdit(campaign)}>
                        Edit
                    </Button>
                    {campaign.status === 'draft' && (
                        <Button size="sm" onClick={() => onSend(campaign.id)}>
                            Send Now
                        </Button>
                    )}
                    {campaign.status === 'active' && (
                        <Button size="sm" variant="outline" onClick={() => onToggleStatus(campaign.id, 'paused')}>
                            Pause
                        </Button>
                    )}
                    {campaign.status === 'paused' && (
                        <Button size="sm" variant="outline" onClick={() => onToggleStatus(campaign.id, 'active')}>
                            Resume
                        </Button>
                    )}
                    <Button 
                        size="sm" 
                        variant="outline" 
                        onClick={() => onDelete(campaign.id)}
                        className="text-red-600 hover:text-red-700 hover:bg-red-50"
                    >
                        Delete
                    </Button>
                </div>
            </div>
            
            <div className="text-xs text-gray-400 border-t pt-2">
                Created: {new Date(campaign.created_at).toLocaleDateString()} • 
                Updated: {new Date(campaign.updated_at).toLocaleDateString()}
            </div>
        </div>
    );
};

export default function AdminCampaigns() {
    const [campaigns, setCampaigns] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [searchTerm, setSearchTerm] = useState('');
    const [selectedType, setSelectedType] = useState('all');
    const [selectedStatus, setSelectedStatus] = useState('all');
    const [showModal, setShowModal] = useState(false);
    const [editingCampaign, setEditingCampaign] = useState(null);
    const [stats, setStats] = useState({});

    useEffect(() => {
        fetchCampaigns();
        fetchStats();
    }, []);

    // Cleanup effect to ensure body scroll is always restored
    useEffect(() => {
        return () => {
            // Ensure body scroll is restored when component unmounts or updates
            document.body.style.overflow = '';
        };
    }, [showModal]);

    // Additional cleanup when modal state changes
    useEffect(() => {
        if (!showModal) {
            // Ensure body scroll is restored when modal closes
            setTimeout(() => {
                document.body.style.overflow = '';
            }, 100);
        }
    }, [showModal]);

    const fetchCampaigns = async () => {
        try {
            setLoading(true);
            const response = await api.get('/campaigns');
            if (response.data.success) {
                setCampaigns(response.data.campaigns);
            } else {
                setError('Failed to load campaigns');
            }
        } catch (err) {
            console.error('Failed to fetch campaigns:', err);
            setError('An error occurred while loading campaigns');
        } finally {
            setLoading(false);
        }
    };

    const fetchStats = async () => {
        try {
            const response = await api.get('/campaigns/stats');
            if (response.data.success) {
                setStats(response.data.stats);
            }
        } catch (err) {
            console.error('Failed to fetch stats:', err);
        }
    };

    const handleCreateCampaign = async (campaignData) => {
        try {
            const response = await api.post('/campaigns', campaignData);
            if (response.data.success) {
                setCampaigns([response.data.campaign, ...campaigns]);
                
                // IMPORTANT: Close modal first, then do other operations
                setShowModal(false);
                setEditingCampaign(null);
                
                // Small delay to ensure modal cleanup runs
                setTimeout(() => {
                    // Ensure body scroll is restored
                    document.body.style.overflow = '';
                    
                    fetchStats(); // Refresh stats
                    
                    // If send_immediately is true, send the campaign
                    if (campaignData.send_immediately) {
                        handleSendCampaign(response.data.campaign.id);
                    }
                }, 100);
            }
        } catch (err) {
            console.error('Failed to create campaign:', err);
            alert('Failed to create campaign. Please try again.');
        }
    };

    const handleUpdateCampaign = async (campaignData) => {
        try {
            const response = await api.put(`/campaigns/${editingCampaign.id}`, campaignData);
            if (response.data.success) {
                setCampaigns(campaigns.map(c => 
                    c.id === editingCampaign.id ? response.data.campaign : c
                ));
                
                // IMPORTANT: Close modal first, then do other operations
                setShowModal(false);
                setEditingCampaign(null);
                
                // Small delay to ensure modal cleanup runs
                setTimeout(() => {
                    // Ensure body scroll is restored
                    document.body.style.overflow = '';
                    
                    fetchStats(); // Refresh stats
                    
                    // If send_immediately is true, send the campaign
                    if (campaignData.send_immediately) {
                        handleSendCampaign(editingCampaign.id);
                    }
                }, 100);
            }
        } catch (err) {
            console.error('Failed to update campaign:', err);
            alert('Failed to update campaign. Please try again.');
        }
    };

    const handleDeleteCampaign = async (campaignId) => {
        if (!confirm('Are you sure you want to delete this campaign?')) return;

        try {
            const response = await api.delete(`/campaigns/${campaignId}`);
            if (response.data.success) {
                setCampaigns(campaigns.filter(c => c.id !== campaignId));
                fetchStats(); // Refresh stats
            }
        } catch (err) {
            console.error('Failed to delete campaign:', err);
            alert('Failed to delete campaign. Please try again.');
        }
    };

    const handleSendCampaign = async (campaignId) => {
        const campaign = campaigns.find(c => c.id === campaignId);
        if (!campaign) return;

        const confirmMessage = `Are you sure you want to send this campaign?\n\nThis will send "${campaign.name}" to the selected audience.`;
        if (!confirm(confirmMessage)) return;

        try {
            const response = await api.post(`/campaigns/${campaignId}/send`);
            if (response.data.success) {
                // Update campaign status
                setCampaigns(campaigns.map(c => 
                    c.id === campaignId 
                        ? { ...c, status: 'sent', sent_count: response.data.results.sent_count }
                        : c
                ));
                
                fetchStats(); // Refresh stats
                
                // Show success message
                alert(`Campaign sent successfully!\n\nSent to: ${response.data.results.sent_count} users\nFailed: ${response.data.results.failed_count} users`);
            }
        } catch (err) {
            console.error('Failed to send campaign:', err);
            alert('Failed to send campaign. Please check the configuration and try again.');
        }
    };

    const handleToggleStatus = async (campaignId, newStatus) => {
        try {
            const response = await api.put(`/campaigns/${campaignId}`, { status: newStatus });
            if (response.data.success) {
                setCampaigns(campaigns.map(c => 
                    c.id === campaignId ? { ...c, status: newStatus } : c
                ));
                fetchStats(); // Refresh stats
            }
        } catch (err) {
            console.error('Failed to update campaign status:', err);
            alert('Failed to update campaign status. Please try again.');
        }
    };

    const handleEditCampaign = (campaign) => {
        setEditingCampaign(campaign);
        setShowModal(true);
    };

    const filteredCampaigns = campaigns.filter(campaign => {
        const matchesSearch = searchTerm === '' || 
            campaign.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
            campaign.subject.toLowerCase().includes(searchTerm.toLowerCase());
        
        const matchesType = selectedType === 'all' || campaign.type === selectedType;
        const matchesStatus = selectedStatus === 'all' || campaign.status === selectedStatus;
        
        return matchesSearch && matchesType && matchesStatus;
    });

    const displayStats = {
        total: stats.total_campaigns || campaigns.length,
        active: stats.active_campaigns || campaigns.filter(c => c.status === 'active').length,
        draft: stats.draft_campaigns || campaigns.filter(c => c.status === 'draft').length,
        sent: stats.sent_campaigns || campaigns.filter(c => c.status === 'sent').length,
        totalSent: stats.total_sent || campaigns.reduce((sum, c) => sum + (c.sent_count || 0), 0),
        totalOpened: stats.total_opened || campaigns.reduce((sum, c) => sum + (c.opened_count || 0), 0),
        totalClicked: stats.total_clicked || campaigns.reduce((sum, c) => sum + (c.clicked_count || 0), 0),
        whatsappCount: stats.by_type?.whatsapp?.count || campaigns.filter(c => c.type === 'whatsapp').length,
        emailCount: stats.by_type?.email?.count || campaigns.filter(c => c.type === 'email').length
    };

    if (loading) {
        return (
            <div className="p-8 max-w-7xl mx-auto">
                <div className="animate-pulse">
                    <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                        {[...Array(4)].map((_, i) => (
                            <div key={i} className="h-20 bg-gray-200 rounded-lg"></div>
                        ))}
                    </div>
                    <div className="space-y-4">
                        {[...Array(3)].map((_, i) => (
                            <div key={i} className="h-32 bg-gray-200 rounded-lg"></div>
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
                        onClick={fetchCampaigns}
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
                    <h1 className="text-3xl font-bold text-gray-900">Campaign Management</h1>
                    <Button 
                        onClick={() => {
                            setEditingCampaign(null);
                            setShowModal(true);
                        }}
                    >
                        Create Campaign
                    </Button>
                </div>

                {/* Enhanced Stats Cards */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6 mb-8">
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-blue-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Total Campaigns</p>
                                <p className="text-2xl font-bold text-gray-900">{displayStats.total}</p>
                            </div>
                            <div className="text-3xl text-blue-500">📊</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-green-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Active</p>
                                <p className="text-2xl font-bold text-gray-900">{displayStats.active}</p>
                            </div>
                            <div className="text-3xl text-green-500">🟢</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-yellow-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Total Sent</p>
                                <p className="text-2xl font-bold text-gray-900">{displayStats.totalSent}</p>
                            </div>
                            <div className="text-3xl text-yellow-500">📤</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-purple-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">Email Campaigns</p>
                                <p className="text-2xl font-bold text-gray-900">{displayStats.emailCount}</p>
                            </div>
                            <div className="text-3xl text-purple-500">📧</div>
                        </div>
                    </div>
                    <div className="bg-white rounded-lg shadow-md p-6 border-l-4 border-emerald-500">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-gray-500">WhatsApp Campaigns</p>
                                <p className="text-2xl font-bold text-gray-900">{displayStats.whatsappCount}</p>
                            </div>
                            <div className="text-3xl text-emerald-500">📱</div>
                        </div>
                    </div>
                </div>

                {/* Filters */}
                <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                    <div className="flex flex-wrap items-center gap-4">
                        <div className="flex-1 min-w-64">
                            <Input
                                placeholder="Search campaigns..."
                                value={searchTerm}
                                onChange={(e) => setSearchTerm(e.target.value)}
                                className="w-full"
                            />
                        </div>
                        <div className="flex items-center gap-2">
                            <label className="text-sm font-medium text-gray-700">Type:</label>
                            <select
                                value={selectedType}
                                onChange={(e) => setSelectedType(e.target.value)}
                                className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                            >
                                <option value="all">All Types</option>
                                <option value="email">Email</option>
                                <option value="whatsapp">WhatsApp</option>
                                <option value="in_app">In-App</option>
                                <option value="push">Push</option>
                                <option value="sms">SMS</option>
                            </select>
                        </div>
                        <div className="flex items-center gap-2">
                            <label className="text-sm font-medium text-gray-700">Status:</label>
                            <select
                                value={selectedStatus}
                                onChange={(e) => setSelectedStatus(e.target.value)}
                                className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                            >
                                <option value="all">All Status</option>
                                <option value="draft">Draft</option>
                                <option value="active">Active</option>
                                <option value="paused">Paused</option>
                                <option value="sent">Sent</option>
                                <option value="failed">Failed</option>
                                <option value="completed">Completed</option>
                            </select>
                        </div>
                        <div className="text-sm text-gray-500">
                            {filteredCampaigns.length} campaign{filteredCampaigns.length !== 1 ? 's' : ''}
                        </div>
                    </div>
                </div>
            </div>

            {/* Campaigns Grid */}
            <div className="space-y-6">
                {filteredCampaigns.length === 0 ? (
                    <div className="text-center py-12">
                        <div className="text-4xl mb-4">📧</div>
                        <h3 className="text-lg font-medium text-gray-900 mb-2">No campaigns found</h3>
                        <p className="text-gray-500 mb-4">
                            {searchTerm || selectedType !== 'all' || selectedStatus !== 'all' 
                                ? "Try adjusting your search or filter criteria." 
                                : "Get started by creating your first campaign."}
                        </p>
                        {!searchTerm && selectedType === 'all' && selectedStatus === 'all' && (
                            <Button 
                                onClick={() => {
                                    setEditingCampaign(null);
                                    setShowModal(true);
                                }}
                            >
                                Create First Campaign
                            </Button>
                        )}
                    </div>
                ) : (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        {filteredCampaigns.map(campaign => (
                            <CampaignCard
                                key={campaign.id}
                                campaign={campaign}
                                onEdit={handleEditCampaign}
                                onDelete={handleDeleteCampaign}
                                onSend={handleSendCampaign}
                                onToggleStatus={handleToggleStatus}
                            />
                        ))}
                    </div>
                )}
            </div>

            {/* Campaign Modal */}
            <Modal
                isOpen={showModal}
                onClose={() => {
                    setShowModal(false);
                    setEditingCampaign(null);
                }}
                title={editingCampaign ? 'Edit Campaign' : 'Create New Campaign'}
                size="lg"
            >
                <CampaignForm
                    campaign={editingCampaign}
                    onSubmit={editingCampaign ? handleUpdateCampaign : handleCreateCampaign}
                    onCancel={() => {
                        setShowModal(false);
                        setEditingCampaign(null);
                    }}
                />
            </Modal>
        </div>
    );
}
