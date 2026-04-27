import { useState, useEffect, useRef } from 'react';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell
} from 'recharts';
import './App.css';

// Import modular components
import Header from './components/common/Header';
import AuthModal from './components/auth/AuthModal';
import TripPlanner from './components/tabs/TripPlanner';
import DailyLimits from './components/tabs/DailyLimits';
import WeeklyLimits from './components/tabs/WeeklyLimits';
import Reference from './components/tabs/Reference';

function App() {
  const [activeTab, setActiveTab] = useState('trip');
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [authMode, setAuthMode] = useState('login'); // 'login' or 'register'
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState('');

  const [userProfile, setUserProfile] = useState({
    username: '',
    email: '',
    full_name: '',
    dob: '',
    location: '',
    licenseNumber: '',
    companyName: ''
  });

  const [authForm, setAuthForm] = useState({
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
    full_name: '',
    dob: '',
    license_number: '',
    company_name: '',
    location: ''
  });

  // Check if user is logged in on app start
  useEffect(() => {
    const token = localStorage.getItem('auth_token');
    if (token) {
      // Verify token and get user info
      fetchUserProfile(token);
    } else {
      // No token found, show auth modal
      setShowAuthModal(true);
    }
  }, []);

  const fetchUserProfile = async (token) => {
    try {
      const response = await fetch('/api/auth/me', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      if (response.ok) {
        const userData = await response.json();
        setUserProfile({
          username: userData.username,
          email: userData.email,
          full_name: userData.full_name || '',
          dob: userData.dob || '',
          location: userData.location || '',
          licenseNumber: userData.license_number || '',
          companyName: userData.company_name || ''
        });
        setIsLoggedIn(true);
      } else {
        // Token invalid, remove it and show auth modal
        localStorage.removeItem('auth_token');
        setShowAuthModal(true);
      }
    } catch (error) {
      console.error('Failed to fetch user profile:', error);
      localStorage.removeItem('auth_token');
      setShowAuthModal(true);
    }
  };

  const handleAuth = async (e) => {
    e.preventDefault();
    setAuthLoading(true);
    setAuthError('');

    try {
      const endpoint = authMode === 'login' ? '/api/auth/login' : '/api/auth/register';
      const payload = authMode === 'login'
        ? { username: authForm.username, password: authForm.password }
        : {
            username: authForm.username,
            email: authForm.email,
            password: authForm.password,
            full_name: authForm.full_name,
            dob: authForm.dob,
            license_number: authForm.license_number,
            company_name: authForm.company_name,
            location: authForm.location
          };

      if (authMode === 'register' && authForm.password !== authForm.confirmPassword) {
        throw new Error('Passwords do not match');
      }

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload)
      });

      const data = await response.json();

      if (response.ok) {
        localStorage.setItem('auth_token', data.access_token);
        await fetchUserProfile(data.access_token);
        setShowAuthModal(false);
        setAuthForm({
          username: '',
          email: '',
          password: '',
          confirmPassword: '',
          full_name: '',
          dob: '',
          license_number: '',
          company_name: '',
          location: ''
        });
      } else {
        setAuthError(data.detail || 'Authentication failed');
      }
    } catch (error) {
      setAuthError(error.message || 'Network error occurred');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('auth_token');
    setIsLoggedIn(false);
    setUserProfile({
      username: '',
      email: '',
      full_name: '',
      dob: '',
      location: '',
      licenseNumber: '',
      companyName: ''
    });
    setShowUserMenu(false);
  };

  const calculateAge = (dob) => {
    const birthDate = new Date(dob);
    const today = new Date();
    let age = today.getFullYear() - birthDate.getFullYear();
    const monthDiff = today.getMonth() - birthDate.getMonth();
    if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birthDate.getDate())) {
      age--;
    }
    return age;
  };

  return (
    <div className="app-shell">
      {/* Authentication Modal - Always available */}
      <AuthModal
        isOpen={showAuthModal}
        onClose={() => setShowAuthModal(false)}
        mode={authMode}
        onModeChange={setAuthMode}
      />

      {isLoggedIn ? (
        <>
          <Header
            isLoggedIn={isLoggedIn}
            userProfile={userProfile}
            showUserMenu={showUserMenu}
            setShowUserMenu={setShowUserMenu}
            setShowAuthModal={setShowAuthModal}
            setAuthMode={setAuthMode}
            handleLogout={handleLogout}
            calculateAge={calculateAge}
          />

          <nav className="tab-nav">
            <button
              className={`tab-button ${activeTab === 'trip' ? 'active' : ''}`}
              onClick={() => setActiveTab('trip')}
            >
              Trip Planner
            </button>
            <button
              className={`tab-button ${activeTab === 'daily' ? 'active' : ''}`}
              onClick={() => setActiveTab('daily')}
            >
              Daily Limits
            </button>
            <button
              className={`tab-button ${activeTab === 'weekly' ? 'active' : ''}`}
              onClick={() => setActiveTab('weekly')}
            >
              Weekly Limits
            </button>
            <button
              className={`tab-button ${activeTab === 'reference' ? 'active' : ''}`}
              onClick={() => setActiveTab('reference')}
            >
              Quick Reference
            </button>
          </nav>

          <main>
            {activeTab === 'trip' && (
              <TripPlanner isLoggedIn={isLoggedIn} />
            )}

            {activeTab === 'daily' && (
              <DailyLimits isLoggedIn={isLoggedIn} />
            )}

            {activeTab === 'weekly' && (
              <WeeklyLimits isLoggedIn={isLoggedIn} />
            )}

            {activeTab === 'reference' && (
              <Reference isLoggedIn={isLoggedIn} />
            )}
          </main>
        </>
      ) : (
        <div className="auth-required-message">
          <div className="auth-message-content">
            <h1>🚛 HOS Calculator & Tracker</h1>
            <p>Please sign in to access the Hours of Service compliance tools.</p>
            <button
              className="auth-btn login-btn"
              onClick={() => {
                setAuthMode('login');
                setShowAuthModal(true);
              }}
            >
              Sign In
            </button>
            <button
              className="auth-btn signup-btn"
              onClick={() => {
                setAuthMode('register');
                setShowAuthModal(true);
              }}
            >
              Create Account
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
