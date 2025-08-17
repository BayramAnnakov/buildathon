# 🧪 Codebase Time Machine - Testing Guide

## ✅ Setup Verification

The application is fully configured and ready to use! The OpenAI API key is automatically loaded from the `.env` file.

Run this to verify setup:
```bash
source venv/bin/activate
python test_setup.py
```

## 🚀 Quick Start Testing

### 1. Web Interface (Recommended for Demo)

```bash
# Start the Streamlit app
streamlit run app.py
```

**What to test:**
1. The app opens at http://localhost:8501
2. Sidebar shows "✅ OpenAI API configured" (no manual key entry needed!)
3. Navigate to "🔍 Analyze Repository"
4. Enter test repo: `https://github.com/octocat/Hello-World`
5. Click "🚀 Start Analysis" and watch the progress
6. After analysis, test the Query Interface with questions like:
   - "What was the purpose of this repository?"
   - "Who are the main contributors?"
7. Check Visualizations page for graphs
8. Generate Insights on the Insights page

### 2. CLI Testing

```bash
# Quick test with a small repository
python cli.py analyze https://github.com/octocat/Hello-World --analyze-ai

# Query the analyzed repository
python cli.py query Hello-World "What changes were made over time?"

# Generate insights
python cli.py insights Hello-World

# List all repositories
python cli.py list
```

### 3. API Server Testing

```bash
# Terminal 1: Start server
cd backend && uvicorn main:app --reload

# Terminal 2: Test endpoints
curl http://localhost:8000/health
curl http://localhost:8000/api/repositories
```

## 📋 Test Checklist

### Basic Functionality
- [ ] Application starts without errors
- [ ] API key loaded automatically from .env
- [ ] Can analyze a repository
- [ ] Can query with natural language
- [ ] Visualizations display correctly
- [ ] Insights are generated

### Data Persistence
- [ ] Analyzed repositories appear in list
- [ ] Queries are saved and retrievable
- [ ] Database persists between sessions

### Error Handling
- [ ] Invalid repository URLs show error
- [ ] Empty queries handled gracefully
- [ ] Network errors don't crash app

## 🎯 Sample Test Flow

1. **Start the app:**
   ```bash
   streamlit run app.py
   ```

2. **Analyze a fun repository:**
   - Small: `https://github.com/octocat/Hello-World` (10 commits, fast)
   - Medium: `https://github.com/vercel/next.js` (real project)
   - Your own: Any public GitHub repo!

3. **Ask interesting questions:**
   - "How did this project evolve?"
   - "What patterns were introduced?"
   - "Who contributed what?"

4. **Explore visualizations:**
   - Complexity trend graph
   - Contributor heatmap
   - Pattern timeline

## 🔍 What Success Looks Like

### ✅ Working Correctly:
- Repository clones in ~5-10 seconds
- Analysis completes showing progress
- Queries return relevant answers in 2-5 seconds
- Visualizations show data points
- No API key prompts (loaded from .env automatically)

### ⚠️ Common Issues & Solutions:

**Issue:** "OpenAI API key not found"
- **Solution:** Check `.env` file exists and contains `OPENAI_API_KEY=sk-...`

**Issue:** Module import errors
- **Solution:** Activate virtual environment: `source venv/bin/activate`

**Issue:** Streamlit won't start
- **Solution:** Install dependencies: `pip install -r backend/requirements.txt`

## 📊 Performance Benchmarks

| Operation | Expected Time |
|-----------|--------------|
| Clone small repo (10 commits) | 5-10 seconds |
| Analyze 50 commits with AI | 30-60 seconds |
| Query response | 2-5 seconds |
| Generate insights | 5-10 seconds |
| Load visualizations | <1 second |

## 🎉 Demo Script

For the best demo experience:

```bash
# 1. Start the web app
streamlit run app.py

# 2. In the browser:
# - Go to "Analyze Repository"
# - Enter: https://github.com/octocat/Hello-World
# - Enable AI Analysis
# - Click Start Analysis

# 3. After analysis:
# - Go to Query Interface
# - Ask: "What is the history of this repository?"
# - View the AI-generated answer

# 4. Show visualizations:
# - Go to Visualizations tab
# - Point out the complexity trend
# - Show contributor activity

# 5. Generate insights:
# - Go to Insights tab
# - Click Generate New Insights
# - Show the AI-generated insights
```

## 🏁 Final Verification

Run the automated test suite:
```bash
python test_functional.py
```

Expected: 90% pass rate (9/10 tests passing)

---

**The application is ready for demonstration!** The API key is automatically loaded from `.env`, no manual configuration needed. Just run `streamlit run app.py` and start exploring any GitHub repository! 🚀