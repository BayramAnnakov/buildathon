# Visual Memory Search Tool - Functional Testing Documentation

## 1. TEST PLAN

### 1.1 Executive Summary
This test plan defines the functional testing strategy for the Visual Memory Search tool, a Python application that indexes screenshots using AI-powered text extraction and visual analysis, enabling natural language search capabilities. The testing will validate that the system meets all functional requirements for indexing, searching, and managing screenshot collections.

### 1.2 Scope and Objectives

#### In Scope:
- Command-line interface functionality (index, search, stats, clear commands)
- Screenshot processing and analysis using GPT-4.1 Vision API
- OCR text extraction from images
- Visual element description extraction
- Vector database storage and retrieval using ChromaDB
- Natural language search functionality
- Confidence score calculation
- Error handling and recovery mechanisms
- File validation and size limits
- Persistent storage between sessions

#### Out of Scope:
- Performance benchmarking beyond basic response times
- Security testing
- API integration testing with OpenAI services
- Cross-platform compatibility testing
- Code-level unit testing
- Non-functional requirements (scalability, load testing)

#### Testing Objectives:
1. Verify all CLI commands function correctly with valid inputs
2. Validate accurate extraction of text and visual descriptions from screenshots
3. Ensure search results are relevant and properly ranked
4. Confirm proper error handling for edge cases and invalid inputs
5. Validate data persistence across sessions
6. Verify file handling limits and constraints

### 1.3 Testing Approach

#### Test Levels:
- **Component Testing**: Individual command functionality
- **Integration Testing**: Command interactions and data flow
- **System Testing**: End-to-end workflows
- **Acceptance Testing**: Requirements validation

#### Test Types:
- **Smoke Testing**: Basic functionality verification
- **Functional Testing**: Feature validation
- **Negative Testing**: Error handling validation
- **Boundary Testing**: Limit validation
- **Regression Testing**: Existing functionality preservation

#### Testing Methodology:
- Manual execution of test cases
- Black-box testing approach
- Requirements-based test design
- Risk-based test prioritization

### 1.4 Test Criteria

#### Entry Criteria:
- Visual Memory Search application deployed and accessible
- Test environment configured with required dependencies
- OpenAI API key configured and valid
- Test data (screenshots) prepared
- ChromaDB accessible and initialized
- Test documentation reviewed and approved

#### Exit Criteria:
- All Critical and High priority test cases executed
- No Critical defects remain open
- 95% of test cases pass successfully
- All regression tests pass
- Test summary report completed

#### Suspension Criteria:
- Critical blocker defects preventing further testing
- API service unavailability
- Environment configuration issues
- Missing critical dependencies

### 1.5 Resources and Schedule

#### Resources Required:
- Test environment with Python 3.8+
- Valid OpenAI API key with GPT-4.1 Vision access
- Test screenshot dataset (minimum 50 images)
- ChromaDB installation
- Disk space for database storage (minimum 1GB)
- Test execution tracking tool/spreadsheet

#### Schedule:
- Test Preparation: 2 days
- Test Execution: 3 days
- Defect Resolution: 2 days
- Regression Testing: 1 day
- Reporting: 1 day
- **Total Duration**: 9 days

### 1.6 Risks and Mitigation

| Risk | Impact | Probability | Mitigation Strategy |
|------|--------|-------------|-------------------|
| OpenAI API rate limits | High | Medium | Implement test data caching, stagger test execution |
| Large image processing failures | Medium | High | Prepare varied file sizes, test with compression |
| Database corruption during testing | High | Low | Regular database backups, isolated test environment |
| Inconsistent GPT-4.1 responses | Medium | Medium | Use deterministic prompts, low temperature settings |
| Test data quality issues | High | Low | Curate diverse screenshot collection, validate beforehand |
| Environment configuration drift | Medium | Medium | Document setup steps, use containerization if possible |

---

## 2. TEST SCENARIOS

### TS-001: Screenshot Indexing Workflow
**Description**: Validate the complete workflow of indexing a folder of screenshots
**Priority**: Critical
**Requirements**: REQ-001, REQ-002
**Test Coverage**:
- Folder path validation
- Image file discovery
- GPT-4.1 Vision API processing
- Text and visual extraction
- Database storage
- Progress tracking

### TS-002: Natural Language Search Operations
**Description**: Verify search functionality with various query types
**Priority**: Critical
**Requirements**: REQ-003, REQ-004
**Test Coverage**:
- Text-based queries
- Visual description queries
- Combined queries
- Result ranking
- Confidence scoring

### TS-003: Database Management Operations
**Description**: Test database statistics and clearing operations
**Priority**: High
**Requirements**: REQ-006
**Test Coverage**:
- View statistics
- Clear database
- Database persistence
- Re-initialization

### TS-004: Error Handling and Recovery
**Description**: Validate system behavior under error conditions
**Priority**: High
**Requirements**: REQ-007
**Test Coverage**:
- Missing files
- Invalid file formats
- Large files
- API failures
- Database errors

### TS-005: Result Limitation and Filtering
**Description**: Test search result control options
**Priority**: Medium
**Requirements**: REQ-005
**Test Coverage**:
- Default result count
- Custom limit option
- Result ordering
- Pagination behavior

### TS-006: File Type and Size Handling
**Description**: Validate support for various image formats and sizes
**Priority**: High
**Requirements**: REQ-001, REQ-007
**Test Coverage**:
- Supported formats (PNG, JPG, JPEG, GIF, BMP, WEBP)
- File size limits
- Corrupted files
- Empty files

### TS-007: Concurrent Operations
**Description**: Test behavior with multiple operations
**Priority**: Medium
**Requirements**: REQ-006
**Test Coverage**:
- Sequential indexing
- Search during indexing
- Multiple search operations
- Database consistency

### TS-008: OCR Text Extraction Accuracy
**Description**: Validate text extraction from various screenshot types
**Priority**: Critical
**Requirements**: REQ-002
**Test Coverage**:
- Clear text screenshots
- Blurred text
- Multiple languages
- Different fonts
- Code snippets

### TS-009: Visual Description Extraction
**Description**: Verify visual element description accuracy
**Priority**: Critical
**Requirements**: REQ-002
**Test Coverage**:
- UI components
- Colors and layouts
- Charts and graphs
- Icons and buttons
- Windows and dialogs

### TS-010: Search Query Types
**Description**: Test various natural language query patterns
**Priority**: High
**Requirements**: REQ-003
**Test Coverage**:
- Exact text matches
- Partial text queries
- Visual element queries
- Combined criteria
- Typos and variations

---

## 3. TEST CASES

### Test Suite: Screenshot Indexing

#### TC-001: Index Valid Screenshot Folder
**Priority**: Critical
**Preconditions**: 
- Application installed and configured
- Folder with 10 valid screenshots exists
- OpenAI API key configured

**Test Steps**:
1. Open terminal in application directory
2. Execute: `python visual_memory.py index ./test_screenshots`
3. Observe progress indicator
4. Wait for completion message

**Expected Results**:
1. Terminal opens successfully
2. Progress bar shows "Analyzing screenshots..."
3. Each image processes without errors
4. Success message: "Successfully indexed 10 screenshots"

**Postconditions**: Database contains 10 indexed screenshots

---

#### TC-002: Index Empty Folder
**Priority**: High
**Preconditions**: 
- Empty folder exists at ./empty_folder

**Test Steps**:
1. Execute: `python visual_memory.py index ./empty_folder`
2. Observe output message

**Expected Results**:
1. Warning message: "No images found in ./empty_folder"
2. No error occurs
3. Database remains unchanged

**Postconditions**: No changes to database

---

#### TC-003: Index Non-Existent Folder
**Priority**: High
**Preconditions**: 
- Folder ./nonexistent does not exist

**Test Steps**:
1. Execute: `python visual_memory.py index ./nonexistent`
2. Observe error message

**Expected Results**:
1. Error message: "Error: Folder ./nonexistent does not exist"
2. Application exits with code 1

**Postconditions**: No changes to database

---

#### TC-004: Index Folder with Mixed File Types
**Priority**: Medium
**Preconditions**: 
- Folder contains: 5 PNG, 3 JPG, 2 TXT, 1 PDF files

**Test Steps**:
1. Execute: `python visual_memory.py index ./mixed_files`
2. Observe file processing

**Expected Results**:
1. Message: "Found 8 images to process"
2. Only image files are processed
3. Non-image files are ignored
4. Success message shows 8 indexed screenshots

**Postconditions**: 8 images indexed in database

---

#### TC-005: Index Large Image File (>20MB)
**Priority**: High
**Preconditions**: 
- Folder contains image larger than 20MB

**Test Steps**:
1. Execute: `python visual_memory.py index ./large_images`
2. Observe warning messages

**Expected Results**:
1. Warning: "File too large (>20MB), skipping: [filename]"
2. Large file is skipped
3. Other valid files are processed
4. Completion message indicates files processed

**Postconditions**: Only files under 20MB are indexed

---

### Test Suite: Search Functionality

#### TC-006: Search with Text Query
**Priority**: Critical
**Preconditions**: 
- Database contains indexed screenshots with text "login error"

**Test Steps**:
1. Execute: `python visual_memory.py search "login error"`
2. Review search results table
3. Verify result ordering

**Expected Results**:
1. Table displays top 5 matches
2. Results show filename, confidence %, text preview, visual preview
3. Highest confidence result appears first
4. Full paths listed below table

**Postconditions**: None

---

#### TC-007: Search with Visual Description Query
**Priority**: Critical
**Preconditions**: 
- Database contains screenshots with blue buttons

**Test Steps**:
1. Execute: `python visual_memory.py search "screenshot with blue button"`
2. Review search results

**Expected Results**:
1. Results include screenshots containing blue buttons
2. Visual preview column shows button descriptions
3. Confidence scores reflect visual match relevance

**Postconditions**: None

---

#### TC-008: Search with Custom Result Limit
**Priority**: High
**Preconditions**: 
- Database contains at least 10 indexed screenshots

**Test Steps**:
1. Execute: `python visual_memory.py search "error" --limit 3`
2. Count displayed results

**Expected Results**:
1. Exactly 3 results displayed
2. Table title shows "Top 3 Matches"
3. Results ordered by confidence

**Postconditions**: None

---

#### TC-009: Search Empty Database
**Priority**: Medium
**Preconditions**: 
- Database is empty (run clear command first)

**Test Steps**:
1. Execute: `python visual_memory.py clear`
2. Execute: `python visual_memory.py search "any query"`

**Expected Results**:
1. Database clears successfully
2. Message: "No results found. Try indexing screenshots first."
3. No error occurs

**Postconditions**: Database remains empty

---

#### TC-010: Search with Special Characters
**Priority**: Medium
**Preconditions**: 
- Database contains indexed screenshots

**Test Steps**:
1. Execute: `python visual_memory.py search "error & warning | alert"`
2. Observe results

**Expected Results**:
1. Search executes without error
2. Results returned based on query interpretation
3. Special characters handled appropriately

**Postconditions**: None

---

### Test Suite: Database Management

#### TC-011: View Statistics
**Priority**: Medium
**Preconditions**: 
- Database contains 15 indexed screenshots

**Test Steps**:
1. Execute: `python visual_memory.py stats`
2. Observe output panel

**Expected Results**:
1. Panel displays: "Total indexed screenshots: 15"
2. Count matches actual indexed files

**Postconditions**: None

---

#### TC-012: Clear Database
**Priority**: High
**Preconditions**: 
- Database contains indexed screenshots

**Test Steps**:
1. Execute: `python visual_memory.py stats` (note count)
2. Execute: `python visual_memory.py clear`
3. Execute: `python visual_memory.py stats`

**Expected Results**:
1. Initial stats show screenshot count
2. Message: "Clearing all indexed screenshots..."
3. Success: "Database cleared"
4. Final stats show: "Total indexed screenshots: 0"

**Postconditions**: Database is empty

---

### Test Suite: Error Handling

#### TC-013: Missing OpenAI API Key
**Priority**: Critical
**Preconditions**: 
- Remove OPENAI_API_KEY from environment

**Test Steps**:
1. Unset OPENAI_API_KEY environment variable
2. Execute: `python visual_memory.py index ./screenshots`

**Expected Results**:
1. Error: "Error: OPENAI_API_KEY not found in environment variables"
2. Message: "Please set your OpenAI API key in the .env file"
3. Application exits with code 1

**Postconditions**: No operations performed

---

#### TC-014: Corrupted Image File
**Priority**: High
**Preconditions**: 
- Create corrupted image file (0 bytes)

**Test Steps**:
1. Create empty file: `touch ./test_screenshots/corrupted.png`
2. Execute: `python visual_memory.py index ./test_screenshots`

**Expected Results**:
1. Warning: "Empty file, skipping: corrupted.png"
2. Other valid files processed normally
3. Completion message excludes corrupted file

**Postconditions**: Valid files indexed, corrupted file skipped

---

#### TC-015: API Rate Limit Handling
**Priority**: Medium
**Preconditions**: 
- Folder with 50+ screenshots

**Test Steps**:
1. Execute: `python visual_memory.py index ./many_screenshots`
2. Monitor for rate limit errors

**Expected Results**:
1. If rate limit hit, error message displayed
2. Processing continues or fails gracefully
3. Partial results may be indexed

**Postconditions**: Partial or complete indexing

---

### Test Suite: Data Persistence

#### TC-016: Persistence Across Sessions
**Priority**: Critical
**Preconditions**: 
- Database empty

**Test Steps**:
1. Execute: `python visual_memory.py index ./folder1`
2. Exit application (Ctrl+C if needed)
3. Execute: `python visual_memory.py stats`
4. Execute: `python visual_memory.py index ./folder2`
5. Execute: `python visual_memory.py stats`

**Expected Results**:
1. First folder indexes successfully
2. Application exits cleanly
3. Stats show folder1 count
4. Second folder indexes successfully
5. Stats show combined count from both folders

**Postconditions**: Database contains all indexed files

---

#### TC-017: Database Recovery After Crash
**Priority**: High
**Preconditions**: 
- Database contains indexed data

**Test Steps**:
1. Note current stats count
2. Simulate crash: Kill process during indexing
3. Restart application
4. Execute: `python visual_memory.py stats`

**Expected Results**:
1. Initial count recorded
2. Process terminates abnormally
3. Application restarts successfully
4. Stats show previously indexed data intact

**Postconditions**: Previous data preserved

---

### Test Suite: Advanced Search Queries

#### TC-018: Combined Text and Visual Query
**Priority**: High
**Preconditions**: 
- Database contains error dialogs with red text

**Test Steps**:
1. Execute: `python visual_memory.py search "error message with red text"`
2. Review results

**Expected Results**:
1. Results prioritize screenshots with both error text AND red visual elements
2. Confidence scores reflect combined match
3. Both text and visual previews show relevant content

**Postconditions**: None

---

#### TC-019: Topic-Based Search
**Priority**: Medium
**Preconditions**: 
- Database contains screenshots of different applications

**Test Steps**:
1. Execute: `python visual_memory.py search "authentication screenshots"`
2. Review topic relevance

**Expected Results**:
1. Results include login screens, password dialogs, auth errors
2. Topics field in metadata contains relevant keywords
3. Results grouped by topic relevance

**Postconditions**: None

---

#### TC-020: Case Sensitivity Test
**Priority**: Low
**Preconditions**: 
- Database contains "ERROR" and "error" text

**Test Steps**:
1. Execute: `python visual_memory.py search "ERROR"`
2. Execute: `python visual_memory.py search "error"`
3. Compare results

**Expected Results**:
1. Both searches return similar results
2. Case-insensitive matching applied
3. Confidence scores may vary slightly

**Postconditions**: None

---

## 4. TEST DATA REQUIREMENTS

### Screenshot Collection Requirements

#### Minimum Dataset:
- **Total Screenshots**: 50 images minimum
- **File Formats**: Mix of PNG (60%), JPG (30%), Other supported (10%)
- **File Sizes**: 
  - Small (<1MB): 20 files
  - Medium (1-5MB): 20 files
  - Large (5-20MB): 8 files
  - Over limit (>20MB): 2 files

#### Content Categories:
1. **Error Messages** (10 screenshots)
   - Application errors
   - System errors
   - Authentication failures
   - Network errors

2. **User Interfaces** (10 screenshots)
   - Login screens
   - Dashboard views
   - Settings panels
   - Dialog boxes

3. **Development Tools** (10 screenshots)
   - Code editors
   - Terminal outputs
   - Debug consoles
   - API responses

4. **Documents** (10 screenshots)
   - PDFs
   - Spreadsheets
   - Text documents
   - Presentations

5. **Web Content** (10 screenshots)
   - Web pages
   - Forms
   - Shopping carts
   - Social media

#### Special Test Cases:
- Blank/white screenshots
- Screenshots with no text (images only)
- Foreign language text
- Code snippets with syntax highlighting
- Charts and graphs
- Dark mode interfaces
- High contrast accessibility modes

### Environment Setup Instructions

#### 1. Prerequisites Installation:
```bash
# Install Python 3.8+
python --version

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### 2. API Configuration:
```bash
# Create .env file
echo "OPENAI_API_KEY=your_api_key_here" > .env

# Verify API access
python -c "from openai import OpenAI; client = OpenAI(); print('API configured')"
```

#### 3. Test Data Preparation:
```bash
# Create test directories
mkdir test_screenshots
mkdir empty_folder
mkdir mixed_files
mkdir large_images

# Copy test images to appropriate folders
# Ensure variety of content and formats
```

#### 4. Database Initialization:
```bash
# Clear any existing database
python visual_memory.py clear

# Verify empty state
python visual_memory.py stats
# Expected: "Total indexed screenshots: 0"
```

#### 5. Validation Checklist:
- [ ] Python environment active
- [ ] All dependencies installed
- [ ] OpenAI API key valid
- [ ] Test folders created
- [ ] Test screenshots prepared
- [ ] Database cleared and ready
- [ ] Application runs without errors

---

## 5. TEST EXECUTION TRACKING

### Test Execution Summary Template

| Test Case ID | Test Case Name | Priority | Status | Executed By | Date | Defects | Notes |
|--------------|----------------|----------|--------|-------------|------|---------|-------|
| TC-001 | Index Valid Screenshot Folder | Critical | | | | | |
| TC-002 | Index Empty Folder | High | | | | | |
| TC-003 | Index Non-Existent Folder | High | | | | | |
| TC-004 | Index Folder with Mixed File Types | Medium | | | | | |
| TC-005 | Index Large Image File | High | | | | | |
| TC-006 | Search with Text Query | Critical | | | | | |
| TC-007 | Search with Visual Description | Critical | | | | | |
| TC-008 | Search with Custom Result Limit | High | | | | | |
| TC-009 | Search Empty Database | Medium | | | | | |
| TC-010 | Search with Special Characters | Medium | | | | | |
| TC-011 | View Statistics | Medium | | | | | |
| TC-012 | Clear Database | High | | | | | |
| TC-013 | Missing OpenAI API Key | Critical | | | | | |
| TC-014 | Corrupted Image File | High | | | | | |
| TC-015 | API Rate Limit Handling | Medium | | | | | |
| TC-016 | Persistence Across Sessions | Critical | | | | | |
| TC-017 | Database Recovery After Crash | High | | | | | |
| TC-018 | Combined Text and Visual Query | High | | | | | |
| TC-019 | Topic-Based Search | Medium | | | | | |
| TC-020 | Case Sensitivity Test | Low | | | | | |

### Defect Report Template

**Defect ID**: DEF-XXX
**Test Case**: TC-XXX
**Summary**: Brief description
**Priority**: Critical/High/Medium/Low
**Steps to Reproduce**:
1. Step 1
2. Step 2

**Expected Result**: What should happen
**Actual Result**: What actually happened
**Environment**: OS, Python version, etc.
**Screenshots/Logs**: Attached evidence
**Status**: Open/In Progress/Resolved/Closed

---

## 6. ACCEPTANCE CRITERIA

### Functional Requirements Verification

| Requirement ID | Description | Test Coverage | Status |
|---------------|-------------|---------------|--------|
| REQ-001 | Accept folder of screenshots as input | TC-001, TC-003, TC-004 | |
| REQ-002 | Extract OCR text AND visual descriptions | TC-001, TC-008, TC-009 | |
| REQ-003 | Handle text-based queries | TC-006, TC-010, TC-018 | |
| REQ-003 | Handle visual-based queries | TC-007, TC-018 | |
| REQ-004 | Return top 5 matches with confidence | TC-006, TC-007 | |
| REQ-005 | Support --limit option | TC-008 | |
| REQ-006 | Persistent storage between sessions | TC-016, TC-017 | |
| REQ-007 | Error handling for missing files | TC-002, TC-003, TC-014 | |
| REQ-007 | Error handling for large images | TC-005 | |
| REQ-007 | Error handling for API failures | TC-013, TC-015 | |

### Sign-off Criteria

The Visual Memory Search tool will be considered ready for release when:

1. **Functional Completeness**:
   - All Critical priority test cases pass
   - 95% of High priority test cases pass
   - 90% of Medium priority test cases pass
   - No Critical defects remain open

2. **Performance Criteria**:
   - Indexing rate: >2 images per minute
   - Search response: <3 seconds for standard query
   - Database operations: <1 second

3. **Reliability Criteria**:
   - No data loss during normal operations
   - Graceful handling of all error conditions
   - Consistent results across multiple test runs

4. **Documentation**:
   - All test cases executed and documented
   - Defect reports complete and tracked
   - Test summary report generated
   - Known issues documented

---

## 7. APPENDICES

### Appendix A: Command Reference

```bash
# Index screenshots
python visual_memory.py index <folder_path>

# Search with default 5 results
python visual_memory.py search "query text"

# Search with custom limit
python visual_memory.py search "query text" --limit 10
python visual_memory.py search "query text" -l 10

# View statistics
python visual_memory.py stats

# Clear database
python visual_memory.py clear

# Help commands
python visual_memory.py --help
python visual_memory.py index --help
python visual_memory.py search --help
```

### Appendix B: Expected Error Messages

| Condition | Expected Message |
|-----------|-----------------|
| Missing API key | "Error: OPENAI_API_KEY not found in environment variables" |
| Folder not found | "Error: Folder [path] does not exist" |
| No images in folder | "No images found in [path]" |
| Empty file | "Warning: Empty file, skipping: [filename]" |
| Large file | "Warning: File too large (>20MB), skipping: [filename]" |
| File not found | "Error: File not found: [path]" |
| No search results | "No results found. Try indexing screenshots first." |
| API error | "Error analyzing [path]: [error details]" |
| Database error | "Error initializing ChromaDB: [error details]" |

### Appendix C: Test Environment Specifications

**Recommended Configuration**:
- OS: macOS 12+ / Ubuntu 20.04+ / Windows 10+
- Python: 3.8 or higher
- RAM: 4GB minimum
- Storage: 2GB free space
- Network: Stable internet for API calls
- Display: For viewing screenshot results

**API Requirements**:
- OpenAI API account
- GPT-4.1 Vision API access
- Sufficient API credits for testing
- Rate limit: 100 requests per minute minimum

### Appendix D: Risk Matrix

| Risk Level | Criteria | Action Required |
|------------|----------|-----------------|
| Critical | Blocks core functionality | Immediate fix required |
| High | Major feature impaired | Fix before release |
| Medium | Minor feature affected | Fix in next iteration |
| Low | Cosmetic or edge case | Document as known issue |

---

*Document Version: 1.0*
*Created: 2025-08-16*
*Test Plan Status: Ready for Review*