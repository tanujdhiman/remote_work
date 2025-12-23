import useAuth from '../../hooks/useAuth';
import { Button, Input } from '../../components/ui';
import { useState } from 'react';
import api from '../../services/api';

export default function Profile() {
    const { user, setUser } = useAuth();
    const [name, setName] = useState(user?.name || '');
    const [company, setCompany] = useState(user?.properties?.company || '');
    const [message, setMessage] = useState('');

    const handleUpdateProfile = async (e) => {
        e.preventDefault();
        setMessage('');
        // This would call a new API endpoint to update the user profile
        // For now, we just show a success message.
        // In a real app:
        // try {
        //   const response = await api.post('/auth/profile', { name, company });
        //   setUser(response.data.user);
        //   setMessage({ type: 'success', text: 'Profile updated successfully!' });
        // } catch (err) {
        //   setMessage({ type: 'error', text: 'Failed to update profile.' });
        // }
        
        // Demo functionality:
        setMessage({ type: 'success', text: 'Profile updated successfully! (Demo)' });
        setTimeout(() => setMessage(''), 3000);
    };

    if (!user) {
        return <div>Loading profile...</div>;
    }

    return (
        <div className="max-w-2xl mx-auto py-10">
            <h1 className="text-3xl font-bold mb-6">Your Profile</h1>
            <div className="bg-white p-8 rounded-lg shadow-md">
                <div className="flex items-center gap-6 mb-8">
                    <img src={user.avatar} alt={user.name} className="w-20 h-20 rounded-full" />
                    <div>
                        <h2 className="text-2xl font-semibold">{user.name}</h2>
                        <p className="text-gray-500">{user.email}</p>
                    </div>
                </div>

                <form onSubmit={handleUpdateProfile} className="space-y-6">
                    {message && (
                        <div className={`p-3 rounded-md text-sm ${message.type === 'success' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                            {message.text}
                        </div>
                    )}
                    <Input label="Full Name" value={name} onChange={e => setName(e.target.value)} />
                    <Input label="Company" value={company} onChange={e => setCompany(e.target.value)} />
                    <Input label="Email Address" value={user.email} disabled />
                    
                    <div className="pt-2">
                        <Button type="submit">Save Changes</Button>
                    </div>
                </form>
            </div>
        </div>
    );
}
