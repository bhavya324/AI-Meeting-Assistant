/**
 * Custom authentication hook.
 */
import { useSelector, useDispatch } from 'react-redux';
import { logout } from '../features/auth/authSlice';

export function useAuth() {
  const dispatch = useDispatch();
  const { user, isAuthenticated, loading, error, accessToken } = useSelector(s => s.auth);

  return {
    user, isAuthenticated, loading, error, accessToken,
    logout: () => dispatch(logout()),
  };
}

export default useAuth;
