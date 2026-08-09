/**
 * Registration page with full signup form.
 */
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { registerUser } from '../features/auth/authSlice';
import { Mail, Lock, User, Building, ArrowRight } from 'lucide-react';

export default function Register() {
  const dispatch = useDispatch();
  const { loading, error } = useSelector(s => s.auth);
  const [form, setForm] = useState({ email: '', password: '', full_name: '', org_name: '' });

  const handleSubmit = (e) => {
    e.preventDefault();
    dispatch(registerUser(form));
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      <h2 className="text-2xl font-bold text-dark-100 text-center">Create account</h2>
      <p className="text-dark-400 text-center text-sm">Start your meeting intelligence journey</p>

      {error && (
        <div className="p-3 bg-accent-rose/10 border border-accent-rose/20 rounded-xl text-accent-rose text-sm">{error}</div>
      )}

      <div className="space-y-4">
        <div className="relative">
          <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-500" />
          <input type="text" placeholder="Full name" required value={form.full_name}
            onChange={e => setForm({ ...form, full_name: e.target.value })} className="input-field pl-10" />
        </div>
        <div className="relative">
          <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-500" />
          <input type="email" placeholder="Email address" required value={form.email}
            onChange={e => setForm({ ...form, email: e.target.value })} className="input-field pl-10" />
        </div>
        <div className="relative">
          <Building className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-500" />
          <input type="text" placeholder="Organization name" value={form.org_name}
            onChange={e => setForm({ ...form, org_name: e.target.value })} className="input-field pl-10" />
        </div>
        <div className="relative">
          <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-500" />
          <input type="password" placeholder="Password (min 8 chars)" required minLength={8} value={form.password}
            onChange={e => setForm({ ...form, password: e.target.value })} className="input-field pl-10" />
        </div>
      </div>

      <button type="submit" disabled={loading} className="btn-primary w-full flex items-center justify-center gap-2">
        {loading ? 'Creating...' : <>Create Account <ArrowRight className="w-4 h-4" /></>}
      </button>

      <p className="text-center text-sm text-dark-400">
        Already have an account?{' '}
        <Link to="/login" className="text-saar-400 hover:text-saar-300 transition-colors">Sign in</Link>
      </p>
    </form>
  );
}
