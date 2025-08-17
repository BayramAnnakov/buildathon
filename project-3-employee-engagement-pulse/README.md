# Employee Engagement Pulse

Real-time team sentiment analysis and burnout detection system powered by AI analysis of Slack conversations.

## Features

### Core Features
- **Real-time Slack Integration**: Monitors selected Slack channels including threads and reactions
- **AI-Powered Sentiment Analysis**: Uses OpenAI GPT-4 or Anthropic Claude for nuanced sentiment scoring
- **Burnout Detection**: Identifies patterns indicating team stress and burnout risk
- **Team Insights**: Generates actionable recommendations for managers
- **Interactive Dashboard**: Beautiful Streamlit interface with real-time visualizations
- **Trend Analysis**: Daily and weekly sentiment trends with moving averages
- **Smart Caching**: SQLite-based caching to minimize API calls
- **Manager & Analyst Views**: Toggle between executive summary and detailed analytics
- **Visual Gauge Metrics**: Real-time team health, morale, engagement, and risk indicators
- **Team Member Cards**: Individual status tracking with color-coded alerts
- **Demo Mode**: Pre-loaded realistic data for testing without Slack connection

### New Advanced Features (v2.1)
- **🌙 Dark Mode**: Toggle between light and dark themes for comfortable viewing
- **📥 Export Capabilities**: Export reports in PDF, CSV, and Markdown formats
- **🔄 API Retry Logic**: Automatic retry with exponential backoff for failed API calls
- **📱 Mobile Responsive**: Optimized layout for mobile and tablet devices
- **🔮 Predictive Analytics**: 7-day burnout risk forecasting using ML models
- **📈 Interactive Charts**: Click on data points for drill-down details
- **🎯 Proactive Recommendations**: AI-generated actions based on predicted trends
- **💡 Confidence Scoring**: Prediction confidence levels based on data quality

## Setup Instructions

### 1. Create Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps)
2. Click "Create New App" → "From scratch"
3. Name your app (e.g., "Employee Pulse") and select your workspace

### 2. Configure OAuth Scopes

In your Slack app settings, go to "OAuth & Permissions" and add these Bot Token Scopes:
- `channels:history` - Read messages from public channels
- `channels:read` - List public channels
- `reactions:read` - Access message reactions
- `users:read` - Get user information
- `groups:history` - (Optional) Read messages from private channels

### 3. Install App to Workspace

1. Click "Install to Workspace"
2. Copy the Bot User OAuth Token (starts with `xoxb-`)

### 4. Set Up Environment

```bash
# Clone the repository
cd project-3-employee-engagement-pulse

# Install dependencies
pip install -r requirements.txt

# Note: New dependencies added for v2.1:
# - reportlab (PDF generation)
# - scipy (predictive modeling)
# - tenacity (retry logic)
# - kaleido (chart export)

# Create .env file
cp .env.example .env
```

### 5. Configure Environment Variables

Edit `.env` file:
```
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
OPENAI_API_KEY=sk-your-openai-key  # Or use Anthropic
# ANTHROPIC_API_KEY=sk-ant-your-key  # Alternative to OpenAI
```

### 6. Run the Application

```bash
streamlit run app.py
```

The app will open at http://localhost:8501

## Usage

### Quick Start with Demo Mode

1. **Try Demo Mode**: Click "Try with Demo Data" or "Load Demo Data" to explore features without Slack
   - Loads 30 days of realistic team conversation data
   - 8 simulated team members with varying engagement levels
   - Pre-configured sentiment analysis and insights

### Full Analysis with Slack Integration

1. **Connect to Slack**: Click "Connect to Slack" in the sidebar
2. **Select Channels**: Choose which channels to analyze
3. **Configure Settings**: 
   - Set lookback period (1-30 days)
   - Choose LLM provider (OpenAI or Anthropic)
   - Toggle bot message inclusion
4. **Run Analysis**: Click "Run Analysis" to process messages
5. **Switch Views**: Toggle between Manager and Analyst views in the top-right
   - **Manager View**: Executive summary with gauges, priority actions, and team cards
   - **Analyst View**: Detailed charts, trends, and technical metrics

### Dashboard Components

#### Manager View
- **Executive Summary**: Four visual gauges showing Team Health, Morale, Engagement, and Risk Level
- **Priority Actions**: Immediate actions required and recommended steps
- **Team Status Cards**: Individual team member cards with color-coded status (🟢 Green, 🟡 Yellow, 🔴 Red)
- **Key Insights**: Strengths, concerns, and trend indicators

#### Analyst View
- **Trends Tab**: Sentiment over time, message volume, engagement patterns
- **Insights Tab**: AI-generated observations and recommendations
- **Teams Tab**: Channel/team comparisons
- **Alerts Tab**: Burnout warnings and risk indicators
- **Predictions Tab**: 7-day forecasts and risk predictions
- **Report Tab**: Downloadable summary report with export options

## Key Metrics

- **Team Health Score** (0-10): Overall team wellbeing metric combining multiple factors
- **Team Morale** (1-10): Average sentiment across all team messages
- **Engagement Level** (0-10): Message activity and participation rates
- **Risk Level** (0-10): Inverse indicator where lower scores mean higher risk
- **Burnout Risk** (Low/Medium/High): Based on sustained negative patterns
- **Individual Status**: Color-coded team member cards for quick identification

## Architecture

```
app.py                    # Main Streamlit application
├── slack_integration/    # Slack API connection
│   ├── client.py        # WebClient wrapper
│   └── fetcher.py       # Message retrieval
├── analysis/            # Core analysis engine
│   ├── sentiment.py     # LLM sentiment analysis
│   ├── trends.py        # Trend calculations
│   ├── insights.py      # Manager insights
│   └── parallel_processor.py # Concurrent processing
├── database/            # Data persistence
│   └── cache.py         # SQLite caching
├── ui/                  # Dashboard components
│   └── progress.py      # Progress tracking
├── utils/               # Utilities
│   ├── logging_config.py # Logging setup
│   ├── export_handler.py # PDF/CSV export
│   └── retry_handler.py  # API retry logic
└── data_generator.py    # Demo data generation
```

## Demo Mode

The app includes a comprehensive demo mode for testing without Slack integration:

- **Instant Access**: Click "Try with Demo Data" on the welcome screen
- **Realistic Data**: 408 messages from 8 team members over 30 days
- **Varied Scenarios**: Simulates different project phases (planning, development, crunch, recovery)
- **Team Dynamics**: Each team member has unique personality and sentiment patterns
- **No API Required**: Uses heuristic sentiment analysis for demo data

## Privacy & Security

- All data is processed locally and cached in SQLite
- Sentiment scores are cached to avoid re-analyzing messages
- No data is sent to external services except the configured LLM API
- Bot only reads channels it's explicitly added to

## Troubleshooting

**"Failed to connect to Slack"**
- Verify your SLACK_BOT_TOKEN is correct
- Ensure the bot has been installed to your workspace

**"No messages found"**
- Check that the bot is added to the selected channels
- Verify the bot has the required permissions

**"LLM API error"**
- Confirm your OpenAI/Anthropic API key is valid
- Check you have available API credits

## Performance Tips

- Start with 7-14 days of data for faster analysis
- Use fewer channels for initial testing
- The app caches results - subsequent runs are faster
- Consider using batch processing for large teams
- Demo mode provides instant results without API calls
- Manager View optimizes for quick executive insights
- Analyst View provides detailed technical analysis

## Recent Updates

### Version 2.1 (Latest - Competition Ready)
- **Predictive Analytics**: Added 7-day burnout risk forecasting with ML models
- **Export Functionality**: PDF, CSV, and Markdown export for all reports
- **Dark Mode Support**: Toggle between light and dark themes
- **Interactive Visualizations**: Click-to-drill-down on all major charts
- **Enhanced Resilience**: API retry logic with exponential backoff
- **Mobile Optimization**: Responsive design for all screen sizes
- **Performance Boost**: Optimized data processing and caching

### Version 2.0
- Added Manager/Analyst view toggle for different user perspectives
- Implemented visual gauge charts for key metrics
- Created team member status cards with color-coded alerts
- Added comprehensive demo data system with realistic scenarios
- Fixed dashboard display issues after demo data loading
- Enhanced UI/UX for better manager comprehension
- Improved error handling and logging throughout