import './Reference.css';

function Reference({ isLoggedIn }) {
  const regulations = [
    {
      title: "Daily Driving Limits",
      content: "Drivers may not drive more than 11 hours following 10 consecutive hours off duty. After driving 11 hours, drivers must take 10 consecutive hours off duty before driving again.",
      keyPoints: [
        "Maximum 11 hours driving per day",
        "10 consecutive hours off duty required",
        "No driving after 14 hours on duty"
      ]
    },
    {
      title: "Weekly Limits",
      content: "Drivers operating under the 70-hour/8-day rule may not drive more than 70 hours in any period of 8 consecutive days. Drivers under the 60-hour/7-day rule may not drive more than 60 hours in any period of 7 consecutive days.",
      keyPoints: [
        "70 hours in 8 consecutive days (70/8 rule)",
        "60 hours in 7 consecutive days (60/7 rule)",
        "Cannot exceed 70 hours in any 8-day period"
      ]
    },
    {
      title: "Rest Breaks",
      content: "Drivers must take a 30-minute break after 8 hours of driving. This break may be satisfied by any non-driving period of 30 consecutive minutes.",
      keyPoints: [
        "30-minute break after 8 hours driving",
        "Break can be non-driving period",
        "Must be consecutive 30 minutes"
      ]
    },
    {
      title: "34-Hour Restart",
      content: "After 34 consecutive hours off duty, drivers may return to the 70/8 or 60/7 limits. This restart applies only once per week.",
      keyPoints: [
        "34 consecutive hours off duty",
        "Resets weekly limits",
        "Once per week only"
      ]
    },
    {
      title: "On-Duty Limits",
      content: "Drivers may not be on duty more than 14 hours following 10 consecutive hours off duty. After 14 hours on duty, drivers must take 10 consecutive hours off duty.",
      keyPoints: [
        "Maximum 14 hours on duty per day",
        "10 consecutive hours off duty required",
        "Includes driving and non-driving work"
      ]
    }
  ];

  const quickReference = [
    {
      category: "Daily Limits",
      items: [
        { label: "Driving", value: "11 hours" },
        { label: "On Duty", value: "14 hours" },
        { label: "Off Duty Required", value: "10 hours" }
      ]
    },
    {
      category: "Weekly Limits",
      items: [
        { label: "70/8 Rule", value: "70 hours / 8 days" },
        { label: "60/7 Rule", value: "60 hours / 7 days" },
        { label: "Restart", value: "34 hours off" }
      ]
    },
    {
      category: "Rest Requirements",
      items: [
        { label: "Break After 8 Hours", value: "30 minutes" },
        { label: "Minimum Off Duty", value: "10 hours" },
        { label: "Weekly Restart", value: "34 hours" }
      ]
    }
  ];

  const commonScenarios = [
    {
      scenario: "Long Distance Trip",
      description: "Planning a cross-country trip with multiple days",
      tips: [
        "Plan for 10-hour off-duty periods between driving days",
        "Include 30-minute breaks every 8 hours",
        "Monitor weekly totals to avoid violations",
        "Use 34-hour restart strategically"
      ]
    },
    {
      scenario: "Local Delivery",
      description: "Multiple short trips within a local area",
      tips: [
        "Track all on-duty time, not just driving",
        "Take breaks between deliveries",
        "Monitor daily 14-hour limit",
        "Plan for adequate rest between days"
      ]
    },
    {
      scenario: "Emergency Situations",
      description: "Handling unexpected delays or emergencies",
      tips: [
        "Document all delays and reasons",
        "Take breaks when possible",
        "Use available off-duty time wisely",
        "Contact dispatch for guidance"
      ]
    }
  ];

  return (
    <div className="reference">
      <div className="reference-header">
        <h2>HOS Regulations Reference</h2>
        <p>Comprehensive guide to Hours of Service rules for commercial drivers</p>
      </div>

      <div className="quick-reference">
        <h3>Quick Reference</h3>
        <div className="quick-grid">
          {quickReference.map((category, index) => (
            <div key={index} className="quick-card">
              <h4>{category.category}</h4>
              <div className="quick-items">
                {category.items.map((item, itemIndex) => (
                  <div key={itemIndex} className="quick-item">
                    <span className="item-label">{item.label}:</span>
                    <span className="item-value">{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="regulations-section">
        <h3>Detailed Regulations</h3>
        <div className="regulations-grid">
          {regulations.map((reg, index) => (
            <div key={index} className="regulation-card">
              <h4>{reg.title}</h4>
              <p className="regulation-content">{reg.content}</p>
              <ul className="key-points">
                {reg.keyPoints.map((point, pointIndex) => (
                  <li key={pointIndex}>{point}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>

      <div className="scenarios-section">
        <h3>Common Scenarios</h3>
        <div className="scenarios-grid">
          {commonScenarios.map((scenario, index) => (
            <div key={index} className="scenario-card">
              <h4>{scenario.scenario}</h4>
              <p className="scenario-description">{scenario.description}</p>
              <div className="tips">
                <h5>Tips:</h5>
                <ul>
                  {scenario.tips.map((tip, tipIndex) => (
                    <li key={tipIndex}>{tip}</li>
                  ))}
                </ul>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="disclaimer">
        <div className="disclaimer-content">
          <h4>⚠️ Important Disclaimer</h4>
          <p>
            This tool is for informational purposes only and does not constitute legal advice.
            Always consult the current FMCSA regulations and your company's policies.
            Regulations may change, and this information should be verified with official sources.
          </p>
          <p>
            For the most current Hours of Service regulations, visit the
            <a href="https://www.fmcsa.dot.gov/regulations/hours-service" target="_blank" rel="noopener noreferrer">
              FMCSA Hours of Service page
            </a>.
          </p>
        </div>
      </div>
    </div>
  );
}

export default Reference;