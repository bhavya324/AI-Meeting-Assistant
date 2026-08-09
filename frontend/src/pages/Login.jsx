/**
 * Login page with email/password form.
 */
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { loginUser, clearError } from '../features/auth/authSlice';
import { Mail, Lock, ArrowRight } from 'lucide-react';

export default function Login() {
  const dispatch = useDispatch();
  const { loading, error } = useSelector(s => s.auth);
  const [form, setForm] = useState({ email: '', password: '' });

  const handleSubmit = (e) => {
    e.preventDefault();
    dispatch(loginUser(form));
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      <h2 className="text-2xl font-bold text-dark-100 text-center">Welcome back</h2>
      <p className="text-dark-400 text-center text-sm">Sign in to your account</p>

      {error && (
        <div className="p-3 bg-accent-rose/10 border border-accent-rose/20 rounded-xl text-accent-rose text-sm">
          {error}
        </div>
      )}

      <div className="space-y-4">
        <div className="relative">
          <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-500" />
          <input type="email" placeholder="Email address" required value={form.email}
            onChange={e => setForm({ ...form, email: e.target.value })}
            className="input-field pl-10" />
        </div>
        <div className="relative">
          <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-500" />
          <input type="password" placeholder="Password" required minLength={8} value={form.password}
            onChange={e => setForm({ ...form, password: e.target.value })}
            className="input-field pl-10" />
        </div>
      </div>

      <button type="submit" disabled={loading}
        className="btn-primary w-full flex items-center justify-center gap-2">
        {loading ? 'Signing in...' : <>Sign In <ArrowRight className="w-4 h-4" /></>}
      </button>

      <p className="text-center text-sm text-dark-400">
        Don't have an account?{' '}
        <Link to="/register" className="text-saar-400 hover:text-saar-300 transition-colors">Create one</Link>
      </p>
    </form>
  );
}
