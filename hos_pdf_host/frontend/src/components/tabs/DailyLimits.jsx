import { useState } from 'react';
import './DailyLimits.css';

function DailyLimits({ isLoggedIn }) {
  const [dailyData, setDailyData] = useState({
    shiftStart: '',
    shiftEnd: '',
    drivingHours: '',
    breakHours: '',
    location: 'Indore, Madhya Pradesh',
    timeZone: 'Asia/Kolkata'
  });
  const [dailyResults, setDailyResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleInputChange = (field, value) => {
    setDailyData(prev => ({ ...prev, [field]: value }));
  };

  const calculateDailyLimits = async () => {
    if (!dailyData.shiftStart || !dailyData.shiftEnd || !dailyData.drivingHours) {
      alert('Please fill in all required fields');
      return;
    }

    setLoading(true);

    try {
      const params = new URLSearchParams({
        shift_start: dailyData.shiftStart,
        shift_end: dailyData.shiftEnd,
        driving_hours: dailyData.drivingHours,
        break_hours: dailyData.breakHours || 0
      });

      const response = await fetch(`/api/hos/daily-limits?${params}`);
      const results = await response.json();
      setDailyResults(results);
    } catch (error) {
      console.error('Calculation failed:', error);
      alert('Calculation failed. Please check your inputs.');
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'compliant': return '#10b981';
      case 'warning': return '#f59e0b';
      case 'violation': return '#ef4444';
      default: return '#6b7280';
    }
  };

  return (
    <div className="daily-limits">
      <div className="form-section">
        <h3>Daily Hours Tracking</h3>
        <div className="form-grid">
          <div className="form-group">
            <label>Shift Start Time</label>
            <input
              type="datetime-local"
              value={dailyData.shiftStart}
              onChange={(e) => handleInputChange('shiftStart', e.target.value)}
            />
          </div>

          <div className="form-group">
            <label>Shift End Time</label>
            <input
              type="datetime-local"
              value={dailyData.shiftEnd}
              onChange={(e) => handleInputChange('shiftEnd', e.target.value)}
            />
          </div>

          <div className="form-group">
            <label>Driving Hours</label>
            <input
              type="number"
              value={dailyData.drivingHours}
              onChange={(e) => handleInputChange('drivingHours', e.target.value)}
              placeholder="0"
              step="0.5"
              min="0"
            />
          </div>

          <div className="form-group">
            <label>Break Hours</label>
            <input
              type="number"
              value={dailyData.breakHours}
              onChange={(e) => handleInputChange('breakHours', e.target.value)}
              placeholder="0"
              step="0.25"
              min="0"
            />
          </div>
        </div>

        <button
          className="calculate-btn"
          onClick={calculateDailyLimits}
          disabled={loading}
        >
          {loading ? 'Calculating...' : 'Calculate Limits'}
        </button>
      </div>

      {dailyResults && (
        <div className="results-section">
          <h3>Daily Compliance Results</h3>
          <div className="compliance-overview">
            <div className="status-indicator">
              <div
                className="status-light"
                style={{ backgroundColor: getStatusColor(dailyResults.compliance_status) }}
              ></div>
              <span className="status-text">
                {dailyResults.compliance_status.toUpperCase()}
              </span>
            </div>
          </div>

          <div className="results-grid">
            <div className="result-card">
              <h4>Remaining Driving Hours</h4>
              <p className="result-value">{dailyResults.remaining_driving_hours}</p>
              <p className="result-label">of 11-hour limit</p>
            </div>

            <div className="result-card">
              <h4>Remaining Window Time</h4>
              <p className="result-value">{dailyResults.remaining_window_hours}</p>
              <p className="result-label">of 14-hour limit</p>
            </div>

            <div className="result-card">
              <h4>Break Requirement</h4>
              <p className={`result-value ${dailyResults.break_compliant ? 'compliant' : 'violation'}`}>
                {dailyResults.break_compliant ? 'Met' : 'Not Met'}
              </p>
              <p className="result-label">30-min break after 8h driving</p>
            </div>

            <div className="result-card">
              <h4>Total Shift Hours</h4>
              <p className="result-value">{dailyResults.total_shift_hours}</p>
              <p className="result-label">Current shift duration</p>
            </div>
          </div>

          <div className="compliance-details">
            <h4>FMCSA Requirements Check</h4>
            <div className="requirement-list">
              <div className="requirement-item">
                <span className="requirement-icon">✓</span>
                <span>11-hour driving limit: {dailyResults.remaining_driving_hours >= 0 ? 'PASS' : 'FAIL'}</span>
              </div>
              <div className="requirement-item">
                <span className="requirement-icon">✓</span>
                <span>14-hour window limit: {dailyResults.remaining_window_hours >= 0 ? 'PASS' : 'FAIL'}</span>
              </div>
              <div className="requirement-item">
                <span className="requirement-icon">✓</span>
                <span>30-minute break: {dailyResults.break_compliant ? 'PASS' : 'FAIL'}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default DailyLimits;