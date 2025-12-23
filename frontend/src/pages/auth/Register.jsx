import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import useAuth from '../../hooks/useAuth';
import { Button, Input } from '../../components/ui'; // CHANGED THIS LINE

export default function Register() {
  const [formData, setFormData] = useState({ name: '', email: '', password: '', confirm_password: '' });
  const [errors, setErrors] = useState({});
  const navigate = useNavigate();
  const { register } = useAuth();

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrors({});
    if (formData.password !== formData.confirm_password) {
      setErrors({ confirm_password: "Passwords do not match." });
      return;
    }

    try {
      const response = await register(formData);
      if (response.success) {
        navigate('/dashboard');
      } else {
        setErrors(response.errors || { form: 'Registration failed.' });
      }
    } catch (err) {
      setErrors({ form: 'An error occurred. Please try again.' });
    }
  };

  return (
    <div className="flex justify-center items-center py-12">
      <div className="w-full max-w-md p-8 space-y-6 bg-white rounded-lg shadow-md">
        <h2 className="text-2xl font-bold text-center">Create your account</h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          {errors.form && <p className="text-red-500 text-sm">{errors.form}</p>}
          <Input label="Full Name" name="name" value={formData.name} onChange={handleChange} error={errors.name} required />
          <Input label="Email Address" name="email" type="email" value={formData.email} onChange={handleChange} error={errors.email} required />
          <Input label="Password" name="password" type="password" value={formData.password} onChange={handleChange} error={errors.password} required />
          <Input label="Confirm Password" name="confirm_password" type="password" value={formData.confirm_password} onChange={handleChange} error={errors.confirm_password} required />
          <Button type="submit" className="w-full">Create Account</Button>
        </form>
         <p className="text-sm text-center text-gray-600">
          Already have an account? <Link to="/login" className="font-medium text-blue-600 hover:text-blue-500">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
