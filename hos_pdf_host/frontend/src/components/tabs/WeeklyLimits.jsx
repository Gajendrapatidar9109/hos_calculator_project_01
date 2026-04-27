import { useState } from 'react';
import './WeeklyLimits.css';

function WeeklyLimits({ isLoggedIn }) {
  const [weeklyData, setWeeklyData] = useState({
    scheduleType: '70h_8d',
    startDate: '',
    dailyHours: Array(8).fill(''),
    location: 'Indore, Madhya Pradesh',
    timeZone: 'Asia/Kolkata'
  });
  const [weeklyResults, setWeeklyResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleInputChange = (field, value) => {
    setWeeklyData(prev => ({ ...prev, [field]: value }));
  };

  const updateWeeklyDay = (index, value) => {
    const newHours = [...weeklyData.dailyHours];
    newHours[index] = value;
    setWeeklyData({ ...weeklyData, dailyHours: newHours });
  };

  const calculateWeeklyLimits = async () => {
    const filledHours = weeklyData.dailyHours.filter(h => h !== '');
    if (filledHours.length === 0) {
      alert('Please enter at least one day\'s hours');
      return;
    }

    setLoading(true);

    try {
      const params = new URLSearchParams({
        schedule_type: weeklyData.scheduleType,
        daily_hours: weeklyData.dailyHours.join(',')
      });

      const response = await fetch(`/api/hos/weekly-limits?${params}`);
      const results = await response.json();
      setWeeklyResults(results);
    } catch (error) {
      console.error('Calculation failed:', error);
      alert('Calculation failed. Please check your inputs.');
    } finally {
      setLoading(false);
    }
  };

  const prepareWeeklyChartData = () => {
    if (!weeklyResults) return [];

    const startDate = weeklyData.startDate ? new Date(weeklyData.startDate) : new Date();
    return weeklyResults.daily_hours.map((hours, index) => {
      const date = new Date(startDate);
      date.setDate(date.getDate() + index);
      return {
        day: `Day ${index + 1}`,
        date: date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
        hours: parseFloat(hours.toFixed(1)),
        rolling: parseFloat(weeklyResults.rolling_totals[index].toFixed(1)),
        limit: weeklyResults.weekly_limit,
        status: weeklyResults.violations.includes(index) ? 'violation' : weeklyResults.warnings.includes(index) ? 'warning' : 'ok'
      };
    });
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'compliant': return '#10b981';
      case 'warning': return '#f59e0b';
      case 'violation': return '#ef4444';
      default: return '#6b7280';
    }
  };

  const getBarColor = (status) => {
    switch (status) {
      case 'violation': return '#ef4444';
      case 'warning': return '#f59e0b';
      default: return '#10b981';
    }
  };

  return (
    <div className="weekly-limits">
      <div className="form-section">
        <h3>Weekly Hours Tracking</h3>
        <div className="form-row">
          <div className="form-group">
            <label>Schedule Type</label>
            <select
              value={weeklyData.scheduleType}
              onChange={(e) => handleInputChange('scheduleType', e.target.value)}
            >
              <option value="70h_8d">70 Hours / 8 Days</option>
              <option value="60h_7d">60 Hours / 7 Days</option>
            </select>
          </div>

          <div className="form-group">
            <label>Week Start Date</label>
            <input
              type="date"
              value={weeklyData.startDate}
              onChange={(e) => handleInputChange('startDate', e.target.value)}
            />
          </div>
        </div>

        <div className="weekly-grid">
          {weeklyData.dailyHours.map((hours, index) => (
            <div key={index} className="day-input">
              <label>Day {index + 1}</label>
              <input
                type="number"
                value={hours}
                onChange={(e) => updateWeeklyDay(index, e.target.value)}
                placeholder="0"
                step="0.5"
                min="0"
              />
            </div>
          ))}
        </div>

        <button
          className="calculate-btn"
          onClick={calculateWeeklyLimits}
          disabled={loading}
        >
          {loading ? 'Calculating...' : 'Calculate Weekly Limits'}
        </button>
      </div>

      {weeklyResults && (
        <div className="results-section">
          <h3>Weekly Compliance Results</h3>

          <div className="compliance-summary">
            <div className="summary-card">
              <h4>Schedule Type</h4>
              <p>{weeklyResults.schedule_type === '70h_8d' ? '70 Hours / 8 Days' : '60 Hours / 7 Days'}</p>
            </div>
            <div className="summary-card">
              <h4>Weekly Limit</h4>
              <p>{weeklyResults.weekly_limit} hours</p>
            </div>
            <div className="summary-card">
              <h4>Max Rolling Total</h4>
              <p>{weeklyResults.max_rolling_total} hours</p>
            </div>
            <div className="summary-card">
              <h4>Status</h4>
              <p className={`status-text ${weeklyResults.compliance_status}`}>
                {weeklyResults.compliance_status.toUpperCase()}
              </p>
            </div>
          </div>

          <div className="chart-section">
            <h4>Daily Hours & Rolling Totals</h4>
            <div className="chart-container">
              {prepareWeeklyChartData().map((day, index) => (
                <div key={index} className="chart-bar">
                  <div className="bar-info">
                    <span className="bar-label">{day.day}</span>
                    <span className="bar-value">{day.hours}h</span>
                  </div>
                  <div className="bar-container">
                    <div
                      className="bar-fill"
                      style={{
                        width: `${Math.min((day.hours / day.limit) * 100, 100)}%`,
                        backgroundColor: getBarColor(day.status)
                      }}
                    ></div>
                  </div>
                  <div className="rolling-info">
                    <span>Rolling: {day.rolling}h</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="alerts-section">
            {weeklyResults.warnings.length > 0 && (
              <div className="alert warning">
                <h4>⚠️ Warnings</h4>
                <p>Approaching limit on days: {weeklyResults.warnings.map(d => d + 1).join(', ')}</p>
              </div>
            )}

            {weeklyResults.violations.length > 0 && (
              <div className="alert violation">
                <h4>🚫 Violations</h4>
                <p>Exceeded limit on days: {weeklyResults.violations.map(d => d + 1).join(', ')}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default WeeklyLimits;