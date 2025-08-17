# Codebase Time Machine - Functional Testing Documentation

## TEST PLAN

### Executive Summary

This test plan outlines the comprehensive functional testing strategy for the Codebase Time Machine application, a tool that analyzes git repositories using AI to understand code evolution. The testing will ensure all components function correctly individually and integrate seamlessly to provide reliable repository analysis, semantic search, and insight generation capabilities.

### Scope and Objectives

**In Scope:**
- Web Interface (Streamlit) functionality testing
- CLI Tool command validation
- Backend API endpoint testing
- Git repository analysis features
- AI-powered semantic analysis
- Data persistence and retrieval
- Visualization generation and accuracy
- Real-time WebSocket communication
- Error handling and edge cases

**Out of Scope:**
- Performance benchmarking beyond functional requirements
- Security penetration testing
- Infrastructure and deployment testing
- Cross-browser compatibility beyond Chrome/Firefox/Safari
- Load testing with concurrent users

**Objectives:**
- Verify all user-facing features work as specified
- Ensure data integrity throughout the analysis pipeline
- Validate AI integration provides meaningful results
- Confirm error handling prevents application crashes
- Test integration between all system components

### Testing Approach

**Testing Levels:**
1. Component Testing - Individual modules (git_analyzer, semantic_engine, database, etc.)
2. Integration Testing - Component interactions and data flow
3. End-to-End Testing - Complete user workflows
4. API Testing - REST endpoints and WebSocket connections
5. UI Testing - Web interface and CLI functionality

**Testing Types:**
- Functional Testing - Feature verification
- Boundary Testing - Input limits and edge cases
- Negative Testing - Invalid inputs and error scenarios
- Regression Testing - After bug fixes

### Test Criteria

**Entry Criteria:**
- Application deployed in test environment
- Database initialized and accessible
- OpenAI API key configured
- Sample git repositories available for testing
- Test data prepared

**Exit Criteria:**
- All Critical and High priority test cases passed
- No Critical defects remain open
- 95% of Medium priority test cases passed
- Test execution report generated
- Known issues documented

**Pass/Fail Criteria:**
- Test passes if actual results match expected results exactly
- Test fails if any deviation from expected behavior
- Blocked if prerequisites not met

### Resources and Schedule

**Resources Required:**
- Test Environment with all dependencies installed
- Valid OpenAI API key with sufficient credits
- Access to various git repositories (small, medium, large)
- ChromaDB instance for vector storage
- SQLite database
- Network connectivity for repository cloning

**Test Schedule:**
- Component Testing: 2 days
- Integration Testing: 2 days
- End-to-End Testing: 3 days
- Regression Testing: 1 day
- Report Generation: 1 day

### Risks and Mitigation

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| OpenAI API rate limits | High | High | Use mock responses for bulk testing |
| Large repository timeout | Medium | Medium | Test with varied repository sizes |
| Network connectivity issues | Low | High | Use local git repositories when possible |
| Database corruption | Low | High | Backup database before each test suite |
| Inconsistent AI responses | Medium | Low | Focus on response structure, not exact content |

## TEST SCENARIOS

### TS-001: Repository Analysis Workflow
**Description:** Complete workflow from repository URL input to analysis completion
**Priority:** Critical
**Prerequisites:** Valid repository URL, OpenAI API key configured
**Scope:** 
- Repository cloning
- Commit extraction
- AI analysis
- Data persistence
- Index building

### TS-002: Natural Language Query Processing
**Description:** User asks questions about repository evolution and receives relevant answers
**Priority:** Critical
**Prerequisites:** Repository already analyzed with AI
**Scope:**
- Query input validation
- Semantic search execution
- Answer generation
- Result relevance

### TS-003: Visualization Generation
**Description:** Generate and display various visualizations from repository data
**Priority:** High
**Prerequisites:** Repository analyzed with commit data
**Scope:**
- Complexity trend charts
- Contributor heatmaps
- Pattern timeline
- Data accuracy

### TS-004: Multi-Repository Management
**Description:** Handle multiple repositories simultaneously
**Priority:** High
**Prerequisites:** Multiple repositories available
**Scope:**
- Repository switching
- Data isolation
- Concurrent analysis

### TS-005: CLI Tool Operations
**Description:** Execute all CLI commands successfully
**Priority:** High
**Prerequisites:** CLI tool installed, environment configured
**Scope:**
- analyze command
- query command
- insights command
- list command

### TS-006: Real-time Progress Updates
**Description:** WebSocket communication for analysis progress
**Priority:** Medium
**Prerequisites:** WebSocket connection available
**Scope:**
- Connection establishment
- Progress message format
- Error broadcasting

### TS-007: Error Recovery
**Description:** Application handles errors gracefully
**Priority:** High
**Prerequisites:** Various error conditions possible
**Scope:**
- Invalid inputs
- Network failures
- API errors
- Database errors

### TS-008: Insight Generation
**Description:** AI generates meaningful insights from repository data
**Priority:** Medium
**Prerequisites:** Repository analyzed, statistics calculated
**Scope:**
- Insight types
- Relevance
- Storage and retrieval

## TEST CASES

### TC-001: Clone Public GitHub Repository
**Priority:** Critical
**Preconditions:** 
- Application running
- Valid GitHub repository URL available
- Network connectivity

**Test Steps:**
1. Navigate to "Analyze Repository" page
2. Enter repository URL: https://github.com/facebook/react
3. Set Max Commits to 100
4. Enable AI Analysis checkbox
5. Click "Start Analysis" button

**Expected Results:**
- Progress bar appears and updates incrementally
- Status messages display: "Cloning repository...", "Analyzing commits...", etc.
- Analysis completes without errors
- Success message displays with repository statistics
- Repository appears in sidebar selector

**Postconditions:** Repository data stored in database

### TC-002: Clone Invalid Repository URL
**Priority:** High
**Preconditions:** Application running

**Test Steps:**
1. Navigate to "Analyze Repository" page
2. Enter invalid URL: https://github.com/nonexistent/repository
3. Click "Start Analysis" button

**Expected Results:**
- Error message displays: "Error: Repository not found" or similar
- No partial data saved to database
- Application remains responsive

**Postconditions:** No changes to database

### TC-003: Analyze Repository Without API Key
**Priority:** High
**Preconditions:** 
- OpenAI API key not set
- Application running

**Test Steps:**
1. Ensure OPENAI_API_KEY environment variable is unset
2. Navigate to "Analyze Repository" page
3. Enter valid repository URL
4. Enable AI Analysis checkbox
5. Click "Start Analysis" button

**Expected Results:**
- Error message displays: "Please set your OpenAI API key in the sidebar"
- Repository cloned but no AI analysis performed
- Basic commit data saved without semantic analysis

**Postconditions:** Partial repository data in database

### TC-004: Query Repository Evolution
**Priority:** Critical
**Preconditions:**
- Repository analyzed with AI enabled
- Repository selected in sidebar

**Test Steps:**
1. Navigate to "Query Interface" page
2. Enter question: "How did the authentication system evolve?"
3. Click "Get Answer" button

**Expected Results:**
- Loading spinner appears
- Answer generated within 30 seconds
- Answer includes relevant commit references
- Related commits displayed below answer
- Query saved to recent queries

**Postconditions:** Query stored in database

### TC-005: Empty Query Submission
**Priority:** Medium
**Preconditions:** Repository selected

**Test Steps:**
1. Navigate to "Query Interface" page
2. Leave question field empty
3. Click "Get Answer" button

**Expected Results:**
- No request sent
- No error displayed
- Application remains on same page

**Postconditions:** No changes

### TC-006: Generate Complexity Visualization
**Priority:** High
**Preconditions:** Repository with multiple commits analyzed

**Test Steps:**
1. Navigate to "Visualizations" page
2. Ensure repository selected
3. Observe "Complexity Trend Over Time" chart

**Expected Results:**
- Chart displays with two subplots
- Code Size Evolution shows cumulative line changes
- Files Changed per Commit shows bar chart
- Data points correspond to actual commits
- Interactive hover shows commit details

**Postconditions:** None

### TC-007: Generate Contributor Heatmap
**Priority:** Medium
**Preconditions:** Repository with multiple contributors analyzed

**Test Steps:**
1. Navigate to "Visualizations" page
2. Scroll to "Contributor Activity" section
3. Observe heatmap visualization

**Expected Results:**
- Heatmap displays top 10 contributors
- X-axis shows months
- Y-axis shows contributor names
- Color intensity represents commit count
- Values displayed in cells

**Postconditions:** None

### TC-008: CLI Analyze Command
**Priority:** High
**Preconditions:** CLI tool installed, terminal open

**Test Steps:**
1. Run: `python cli.py analyze https://github.com/simple/repo --max-commits 50 --analyze-ai`
2. Observe output

**Expected Results:**
- Progress indicators display
- Repository cloned successfully
- Commits analyzed
- Summary table displays
- Top contributors listed
- No errors

**Postconditions:** Repository in database

### TC-009: CLI Query Command
**Priority:** High
**Preconditions:** Repository analyzed via CLI

**Test Steps:**
1. Run: `python cli.py query "repo" "What patterns were introduced?"`
2. Observe output

**Expected Results:**
- Answer displayed in formatted panel
- Relevant commits listed
- Query completed within reasonable time

**Postconditions:** Query saved

### TC-010: CLI List Command
**Priority:** Medium
**Preconditions:** At least one repository analyzed

**Test Steps:**
1. Run: `python cli.py list`
2. Observe output

**Expected Results:**
- Table displays all analyzed repositories
- Columns show: ID, Name, URL, Commits, Contributors, Analyzed date
- Formatting is correct

**Postconditions:** None

### TC-011: API Repository Analysis Endpoint
**Priority:** Critical
**Preconditions:** API server running

**Test Steps:**
1. Send POST request to `/api/analyze-repo`:
   ```json
   {
     "url": "https://github.com/test/repo",
     "max_commits": 100
   }
   ```
2. Check response

**Expected Results:**
- HTTP 200 response
- Response contains repository_id
- Status shows "analysis_started"
- Background task initiated

**Postconditions:** Analysis running in background

### TC-012: API Query Endpoint
**Priority:** Critical
**Preconditions:** Repository analyzed, API running

**Test Steps:**
1. Send POST request to `/api/query`:
   ```json
   {
     "repository_id": 1,
     "question": "What are the main features?"
   }
   ```
2. Check response

**Expected Results:**
- HTTP 200 response
- Response contains answer and relevant_commits
- Answer is relevant to question

**Postconditions:** Query saved

### TC-013: WebSocket Connection
**Priority:** Medium
**Preconditions:** API server running

**Test Steps:**
1. Establish WebSocket connection to `ws://localhost:8000/ws`
2. Send test message
3. Observe response

**Expected Results:**
- Connection established successfully
- Echo response received
- Connection remains stable

**Postconditions:** None

### TC-014: Generate New Insights
**Priority:** Medium
**Preconditions:** Repository analyzed with commits

**Test Steps:**
1. Navigate to "Insights" page
2. Click "Generate New Insights" button
3. Wait for completion

**Expected Results:**
- Loading spinner appears
- Multiple insights generated
- Each insight has icon, title, and description
- Insights are relevant to repository

**Postconditions:** Insights saved to database

### TC-015: Handle Large Repository
**Priority:** High
**Preconditions:** Large repository URL (>1000 commits)

**Test Steps:**
1. Navigate to "Analyze Repository" page
2. Enter large repository URL
3. Set Max Commits to 5000
4. Start analysis

**Expected Results:**
- Analysis proceeds without timeout
- Progress updates continue
- Memory usage remains stable
- Partial results if interrupted

**Postconditions:** Repository data saved

### TC-016: Concurrent Repository Analysis
**Priority:** Medium
**Preconditions:** Multiple repository URLs

**Test Steps:**
1. Start analysis of repository A
2. While A is analyzing, start analysis of repository B
3. Monitor both progress

**Expected Results:**
- Both analyses proceed
- Progress updates don't interfere
- Data correctly separated
- No database conflicts

**Postconditions:** Both repositories in database

### TC-017: Repository Without Commits
**Priority:** Low
**Preconditions:** Empty repository URL

**Test Steps:**
1. Analyze empty repository
2. Check results

**Expected Results:**
- Analysis completes
- Shows 0 commits
- No errors
- Appropriate message displayed

**Postconditions:** Empty repository record created

### TC-018: Special Characters in Queries
**Priority:** Medium
**Preconditions:** Repository analyzed

**Test Steps:**
1. Submit query with special characters: "What's the <script>alert('test')</script> purpose?"
2. Check response

**Expected Results:**
- Query processed safely
- No script execution
- Special characters handled properly

**Postconditions:** Query saved with escaped characters

### TC-019: API Rate Limit Handling
**Priority:** High
**Preconditions:** OpenAI API rate limit approaching

**Test Steps:**
1. Analyze repository with many commits
2. Trigger multiple AI analyses rapidly

**Expected Results:**
- Rate limit errors handled gracefully
- Partial results saved
- User notified of limitation
- Retry mechanism activates

**Postconditions:** Partial data saved

### TC-020: Database Connection Loss
**Priority:** High
**Preconditions:** Application running

**Test Steps:**
1. Start repository analysis
2. During analysis, interrupt database connection
3. Observe behavior

**Expected Results:**
- Error message displayed
- Application doesn't crash
- Connection retry attempted
- Partial data not corrupted

**Postconditions:** Database in consistent state

### TC-021: Pattern Detection Accuracy
**Priority:** Medium
**Preconditions:** Repository with known patterns

**Test Steps:**
1. Analyze repository with Redux implementation
2. Check pattern detection results

**Expected Results:**
- Redux pattern identified
- Introduction date correct
- Related commits linked
- Pattern timeline accurate

**Postconditions:** Patterns saved

### TC-022: Export Visualization Data
**Priority:** Low
**Preconditions:** Visualizations displayed

**Test Steps:**
1. Generate visualization
2. Attempt to export/save chart data

**Expected Results:**
- Data exportable in standard format
- Values match displayed chart
- No data loss

**Postconditions:** None

### TC-023: Repository Name with Spaces
**Priority:** Medium
**Preconditions:** Repository with spaces in name

**Test Steps:**
1. Analyze repository with spaces in name
2. Query the repository
3. Generate visualizations

**Expected Results:**
- Name handled correctly throughout
- No path errors
- Queries work normally
- Data correctly associated

**Postconditions:** Repository stored with proper name

### TC-024: Session Persistence
**Priority:** Medium
**Preconditions:** Repository selected

**Test Steps:**
1. Select repository in sidebar
2. Navigate between pages
3. Refresh browser
4. Check selected repository

**Expected Results:**
- Selection persists during navigation
- Selection may reset on refresh (document behavior)
- No data loss

**Postconditions:** None

### TC-025: Malformed Git Repository
**Priority:** Medium
**Preconditions:** Corrupted git repository

**Test Steps:**
1. Attempt to analyze corrupted repository
2. Check error handling

**Expected Results:**
- Specific error message about corruption
- No partial data saved
- Application remains stable
- User can try different repository

**Postconditions:** No corrupt data in database

## Test Data Requirements

### Repository URLs for Testing
- Small repository (<50 commits): https://github.com/simple/test-repo
- Medium repository (100-500 commits): https://github.com/standard/project
- Large repository (>1000 commits): https://github.com/facebook/react
- Empty repository: https://github.com/empty/repo
- Private repository: https://github.com/private/repo (for error testing)

### Sample Queries
- "How did the authentication system evolve?"
- "What patterns were introduced over time?"
- "Who are the main contributors to the frontend?"
- "When was Redux integrated?"
- "What major refactoring occurred?"

### Expected Patterns
- Design patterns: Singleton, Factory, Observer
- Architectural patterns: MVC, MVP, MVVM
- Technology adoptions: React, Redux, TypeScript
- Code practices: Testing, Linting, CI/CD

## Defect Tracking

Defects should be logged with:
- Unique ID
- Title and Description
- Steps to Reproduce
- Expected vs Actual Results
- Severity (Critical/High/Medium/Low)
- Priority (P1/P2/P3/P4)
- Screenshots/Logs
- Environment Details
- Assigned To
- Status (New/In Progress/Fixed/Verified/Closed)

## Test Execution Report Template

```
Test Execution Summary
======================
Test Suite: [Name]
Environment: [Details]
Execution Date: [Date]
Tester: [Name]

Overall Statistics:
- Total Test Cases: [Number]
- Executed: [Number]
- Passed: [Number]
- Failed: [Number]
- Blocked: [Number]
- Pass Rate: [Percentage]

Critical Defects: [List]
High Priority Issues: [List]
Recommendations: [Text]
```

## Appendix

### A. Test Environment Setup
1. Install Python 3.8+
2. Install dependencies: `pip install -r requirements.txt`
3. Set environment variable: `export OPENAI_API_KEY='key'`
4. Initialize database: `python -c "from backend.database import init_db; init_db()"`
5. Start backend: `python backend/main.py`
6. Start frontend: `streamlit run app.py`

### B. Common Issues and Solutions
- **Issue**: WebSocket connection fails
  **Solution**: Check CORS settings and firewall rules

- **Issue**: AI analysis takes too long
  **Solution**: Reduce max_commits parameter

- **Issue**: Database locked error
  **Solution**: Close other database connections

### C. Test Automation Opportunities
- API endpoint testing with pytest
- UI automation with Selenium
- Load testing with Locust
- CI/CD integration with GitHub Actions

### D. Compliance Checklist
- [ ] All user inputs validated
- [ ] Error messages user-friendly
- [ ] No sensitive data in logs
- [ ] Database transactions atomic
- [ ] API responses follow standards
- [ ] UI responsive on standard resolutions