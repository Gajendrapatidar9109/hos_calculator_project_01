import { useState } from 'react';
import './TripPlanner.css';

function TripPlanner({ isLoggedIn }) {
  const [tripData, setTripData] = useState({
    currentLocation: '75.8577,22.7196',
    pickupLocation: '72.8777,19.0760',
    dropoffLocation: '77.5946,12.9716',
    cycleUsed: '0',
    scheduleType: '70h_8d',
    location: 'IST (Indian Standard Time)',
    timeZone: 'Asia/Kolkata'
  });
  const [tripResults, setTripResults] = useState(null);
  const [eldLogs, setEldLogs] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleInputChange = (field, value) => {
    setTripData(prev => ({ ...prev, [field]: value }));
  };

  const planTrip = async () => {
    if (!isLoggedIn) {
      alert('Please login to plan trips');
      return;
    }

    if (!tripData.currentLocation || !tripData.pickupLocation || !tripData.dropoffLocation || !tripData.cycleUsed) {
      alert('Please fill in all required fields');
      return;
    }

    setLoading(true);

    try {
      const cycleUsedValue = parseFloat(tripData.cycleUsed);
      if (Number.isNaN(cycleUsedValue)) {
        alert('Please enter a valid number for cycle hours used');
        return;
      }

      const payload = {
        current_location: tripData.currentLocation,
        pickup_location: tripData.pickupLocation,
        dropoff_location: tripData.dropoffLocation,
        cycle_used: cycleUsedValue,
        schedule_type: tripData.scheduleType
      };

      const response = await fetch('/api/trip/plan', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('auth_token')}`
        },
        body: JSON.stringify(payload)
      });
      const results = await response.json();

      if (!response.ok) {
        console.error('Trip planning failed:', results);
        alert(`Trip planning failed: ${results.detail || 'Please check your inputs.'}`);
        return;
      }

      setTripResults(results);
      generateEldLogs(results.timeline);
    } catch (error) {
      console.error('Trip planning failed:', error);
      alert(error.message || 'Trip planning failed. Please check your inputs.');
    } finally {
      setLoading(false);
    }
  };

  const generateEldLogs = (timeline) => {
    const logs = [];
    let currentDay = new Date().toISOString().split('T')[0];
    let dayEvents = [];

    timeline.forEach((event, index) => {
      const eventTime = new Date(event.start);
      const eventDay = eventTime.toISOString().split('T')[0];

      if (eventDay !== currentDay) {
        if (dayEvents.length > 0) {
          logs.push({
            date: currentDay,
            events: dayEvents,
            totalDriving: dayEvents.filter(e => e.type === 'driving').reduce((sum, e) => sum + e.duration, 0),
            totalOnDuty: dayEvents.filter(e => e.type === 'on_duty').reduce((sum, e) => sum + e.duration, 0),
            totalOffDuty: dayEvents.filter(e => e.type === 'off_duty').reduce((sum, e) => sum + e.duration, 0)
          });
        }
        currentDay = eventDay;
        dayEvents = [];
      }

      dayEvents.push({
        time: eventTime.toTimeString().slice(0, 5),
        type: event.type,
        description: event.description,
        duration: event.duration,
        distance: event.distance
      });
    });

    // Add the last day's events
    if (dayEvents.length > 0) {
      logs.push({
        date: currentDay,
        events: dayEvents,
        totalDriving: dayEvents.filter(e => e.type === 'driving').reduce((sum, e) => sum + e.duration, 0),
        totalOnDuty: dayEvents.filter(e => e.type === 'on_duty').reduce((sum, e) => sum + e.duration, 0),
        totalOffDuty: dayEvents.filter(e => e.type === 'off_duty').reduce((sum, e) => sum + e.duration, 0)
      });
    }

    setEldLogs(logs);
  };

  return (
    <div className="trip-planner">
      <div className="form-section">
        <h3>Trip Planning</h3>
        <div className="form-grid">
          <div className="form-group">
            <label>Current Location</label>
            <input
              type="text"
              value={tripData.currentLocation}
              onChange={(e) => handleInputChange('currentLocation', e.target.value)}
              placeholder="e.g., 75.8577,22.7196 or Indore"
            />
          </div>

          <div className="form-group">
            <label>Pickup Location</label>
            <input
              type="text"
              value={tripData.pickupLocation}
              onChange={(e) => handleInputChange('pickupLocation', e.target.value)}
              placeholder="e.g., 72.8777,19.0760 or Mumbai"
            />
          </div>

          <div className="form-group">
            <label>Dropoff Location</label>
            <input
              type="text"
              value={tripData.dropoffLocation}
              onChange={(e) => handleInputChange('dropoffLocation', e.target.value)}
              placeholder="e.g., 77.5946,12.9716 or Bangalore"
            />
          </div>

          <div className="form-group">
            <label>Cycle Hours Used</label>
            <input
              type="number"
              value={tripData.cycleUsed}
              onChange={(e) => handleInputChange('cycleUsed', e.target.value)}
              placeholder="0"
              step="0.5"
            />
          </div>

          <div className="form-group">
            <label>Schedule Type</label>
            <select
              value={tripData.scheduleType}
              onChange={(e) => handleInputChange('scheduleType', e.target.value)}
            >
              <option value="70h_8d">70 Hours / 8 Days</option>
              <option value="60h_7d">60 Hours / 7 Days</option>
            </select>
          </div>
        </div>

        <button
          className="plan-trip-btn"
          onClick={planTrip}
          disabled={loading}
        >
          {loading ? 'Planning Trip...' : 'Plan Trip'}
        </button>
      </div>

      {tripResults && (
        <div className="results-section">
          <h3>Trip Results</h3>
          <div className="results-grid">
            <div className="result-card">
              <h4>Total Distance</h4>
              <p className="result-value">{tripResults.total_distance} miles</p>
            </div>
            <div className="result-card">
              <h4>Total Drive Time</h4>
              <p className="result-value">{tripResults.total_drive_time} hours</p>
            </div>
            <div className="result-card">
              <h4>Total Time</h4>
              <p className="result-value">{tripResults.total_time} hours</p>
            </div>
            <div className="result-card">
              <h4>Fuel Stops</h4>
              <p className="result-value">{tripResults.fuel_stops}</p>
            </div>
            <div className="result-card">
              <h4>HOS Compliant</h4>
              <p className={`result-value ${tripResults.hos_compliant ? 'compliant' : 'violation'}`}>
                {tripResults.hos_compliant ? 'Yes' : 'No'}
              </p>
            </div>
          </div>
        </div>
      )}

      {eldLogs.length > 0 && (
        <div className="eld-logs-section">
          <h3>Electronic Logging Device (ELD) Records</h3>
          {eldLogs.map((log, index) => (
            <div key={index} className="eld-log-day">
              <h4>{log.date}</h4>
              <div className="eld-table">
                <div className="eld-header">
                  <span>Time</span>
                  <span>Duty Status</span>
                  <span>Description</span>
                  <span>Duration</span>
                  <span>Distance</span>
                </div>
                {log.events.map((event, eventIndex) => (
                  <div key={eventIndex} className="eld-row">
                    <span>{event.time}</span>
                    <span className={`duty-status ${event.type}`}>{event.type.replace('_', ' ')}</span>
                    <span>{event.description}</span>
                    <span>{event.duration}h</span>
                    <span>{event.distance}mi</span>
                  </div>
                ))}
                <div className="eld-summary">
                  <span>Daily Totals:</span>
                  <span>Driving: {log.totalDriving}h</span>
                  <span>On Duty: {log.totalOnDuty}h</span>
                  <span>Off Duty: {log.totalOffDuty}h</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default TripPlanner;