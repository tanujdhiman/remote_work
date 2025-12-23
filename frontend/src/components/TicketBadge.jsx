import React from 'react';

const TicketBadge = ({ ticket, size = 'md', showDetails = false }) => {
    if (!ticket) return null;

    const priorityColors = {
        urgent: 'bg-red-500 text-white',
        high: 'bg-orange-500 text-white',
        medium: 'bg-yellow-500 text-white',
        low: 'bg-green-500 text-white'
    };

    const statusColors = {
        open: 'bg-blue-100 text-blue-800',
        in_progress: 'bg-purple-100 text-purple-800',
        resolved: 'bg-green-100 text-green-800',
        closed: 'bg-gray-100 text-gray-800'
    };

    const sizeClasses = {
        sm: 'px-2 py-1 text-xs',
        md: 'px-3 py-1 text-sm',
        lg: 'px-4 py-2 text-base'
    };

    const getSLAStatus = () => {
        if (!ticket.sla_deadline) return null;
        
        const now = new Date();
        const deadline = new Date(ticket.sla_deadline);
        const hoursLeft = (deadline - now) / (1000 * 60 * 60);

        if (hoursLeft < 0) {
            return { status: 'breached', color: 'bg-red-100 text-red-800', text: 'SLA Breached' };
        } else if (hoursLeft < 2) {
            return { status: 'at_risk', color: 'bg-orange-100 text-orange-800', text: 'SLA At Risk' };
        } else {
            return { status: 'on_track', color: 'bg-green-100 text-green-800', text: 'SLA On Track' };
        }
    };

    const slaStatus = getSLAStatus();

    return (
        <div className="flex items-center gap-2">
            {/* Main Ticket Badge */}
            <div className={`inline-flex items-center rounded-full font-medium ${sizeClasses[size]} ${priorityColors[ticket.priority] || priorityColors.low}`}>
                🎫 #{ticket.id}
            </div>

            {/* Status Badge */}
            <div className={`inline-flex items-center rounded-full font-medium ${sizeClasses[size]} ${statusColors[ticket.status] || statusColors.open}`}>
                {ticket.status.replace('_', ' ')}
            </div>

            {/* SLA Status Badge */}
            {slaStatus && (
                <div className={`inline-flex items-center rounded-full font-medium ${sizeClasses[size]} ${slaStatus.color}`}>
                    {slaStatus.text}
                </div>
            )}

            {/* Detailed Info */}
            {showDetails && (
                <div className="text-sm text-gray-600">
                    <div>Priority: {ticket.priority}</div>
                    {ticket.assigned_agent_info && (
                        <div>Agent: {ticket.assigned_agent_info.name}</div>
                    )}
                    {ticket.sla_deadline && (
                        <div>Deadline: {new Date(ticket.sla_deadline).toLocaleString()}</div>
                    )}
                </div>
            )}
        </div>
    );
};

export default TicketBadge;
