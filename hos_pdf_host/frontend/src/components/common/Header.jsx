import './Header.css';

function Header({
  isLoggedIn,
  userProfile,
  showUserMenu,
  setShowUserMenu,
  setShowAuthModal,
  setAuthMode,
  handleLogout,
  calculateAge
}) {
  const openAuthModal = (mode) => {
    setAuthMode(mode);
    setShowAuthModal(true);
  };

  return (
    <header className="main-header">
      <div className="header-left">
        <div className="truck-logo">🚛</div>
        <div className="header-title">
          <h1>HOS Calculator & Tracker</h1>
          <p>FMCSA Hours of Service Compliance Manager</p>
        </div>
      </div>

      <div className="header-right">
        {isLoggedIn ? (
          <div className="user-details-block">
            <div className="user-avatar">{userProfile.username.charAt(0).toUpperCase()}</div>
            <div className="user-info">
              <div className="user-name">{userProfile.username}</div>
              <div className="user-company">{userProfile.companyName}</div>
            </div>
            <button
              className="user-menu-btn"
              onClick={() => setShowUserMenu(!showUserMenu)}
            >
              ▼
            </button>

            {showUserMenu && (
              <div className="user-dropdown">
                <div className="dropdown-header">{userProfile.username}</div>
                <div className="dropdown-item">
                  <span className="item-label">Email:</span>
                  <span className="item-value">{userProfile.email}</span>
                </div>
                <div className="dropdown-item">
                  <span className="item-label">Date of Birth:</span>
                  <span className="item-value">{userProfile.dob} (Age: {calculateAge(userProfile.dob)})</span>
                </div>
                <div className="dropdown-item">
                  <span className="item-label">Location:</span>
                  <span className="item-value">{userProfile.location}</span>
                </div>
                <div className="dropdown-item">
                  <span className="item-label">License:</span>
                  <span className="item-value">{userProfile.licenseNumber}</span>
                </div>
                <div className="dropdown-divider"></div>
                <button className="logout-btn" onClick={handleLogout}>
                  🚪 Logout
                </button>
              </div>
            )}
          </div>
        ) : (
          <div className="auth-buttons">
            <button
              className="auth-btn login-btn"
              onClick={() => openAuthModal('login')}
            >
              Login
            </button>
            <button
              className="auth-btn signup-btn"
              onClick={() => openAuthModal('register')}
            >
              Sign Up
            </button>
          </div>
        )}
      </div>
    </header>
  );
}

export default Header;
