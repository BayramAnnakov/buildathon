# Deployment Instructions for Judges

## Quick Access Options

### Option 1: Streamlit Community Cloud (Recommended)
**Deployment Time: ~5 minutes**

1. **Push to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial deployment"
   git remote add origin YOUR_GITHUB_REPO_URL
   git push -u origin main
   ```

2. **Deploy on Streamlit Cloud**
   - Go to https://streamlit.io/cloud
   - Sign in with GitHub
   - Click "New app"
   - Select your repository
   - Set main file path: `app.py`
   - Click "Deploy"

3. **Add Secrets**
   In Streamlit Cloud app settings, add secrets:
   ```toml
   OPENAI_API_KEY = "your-key"
   SLACK_BOT_TOKEN = "your-token"
   DATABASE_PATH = "./sentiment_cache.db"
   DEFAULT_LOOKBACK_DAYS = 14
   BATCH_SIZE = 50
   ```

### Option 2: Ngrok (Immediate Local Sharing)
**Deployment Time: ~1 minute**

1. **Install ngrok**
   ```bash
   brew install ngrok
   ```

2. **Run the app locally**
   ```bash
   cd project-3-employee-engagement-pulse
   ./run.sh
   ```

3. **Create public tunnel**
   ```bash
   ngrok http 8501
   ```

4. **Share the URL**
   Ngrok provides a public URL like: `https://abc123.ngrok.io`

### Option 3: Render.com
**Deployment Time: ~10 minutes**

1. Create `render.yaml`:
   ```yaml
   services:
     - type: web
       name: employee-engagement-pulse
       env: python
       buildCommand: pip install -r requirements.txt
       startCommand: streamlit run app.py --server.port $PORT --server.address 0.0.0.0
       envVars:
         - key: OPENAI_API_KEY
           sync: false
         - key: SLACK_BOT_TOKEN
           sync: false
   ```

2. Deploy via Render dashboard

## Demo Credentials for Judges

If using demo mode without real Slack:
- The app will use `demo_messages.json` for sample data
- No Slack token required for demo mode

## Access Instructions for Judges

1. **Navigate to the deployed URL**
2. **Features to explore:**
   - Real-time sentiment analysis dashboard
   - Team engagement metrics
   - Predictive analytics
   - Export capabilities (PDF/CSV)
   - Interactive visualizations

## Support

If judges encounter issues:
- Demo mode works without Slack integration
- Sample data is automatically generated
- All visualizations are fully functional

## Performance Notes

- Initial load may take 10-15 seconds
- Dashboard updates every 30 seconds
- Supports 50+ concurrent users