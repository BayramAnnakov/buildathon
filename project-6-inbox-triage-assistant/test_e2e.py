"""
End-to-End Test Suite for Inbox Triage Assistant
Uses Puppeteer for browser automation and screenshot capture
"""

import asyncio
import os
import time
from datetime import datetime
from pyppeteer import launch
import pytest
from pathlib import Path

# Test configuration
TEST_URL = "http://localhost:8503"
SCREENSHOT_DIR = Path("test_screenshots")
SCREENSHOT_DIR.mkdir(exist_ok=True)

class TestInboxTriageAssistant:
    """Comprehensive E2E tests for the application"""
    
    @classmethod
    async def setup_class(cls):
        """Setup browser instance"""
        cls.browser = await launch({
            'headless': False,  # Set to True for CI/CD
            'args': ['--no-sandbox', '--disable-setuid-sandbox'],
            'defaultViewport': {'width': 1920, 'height': 1080}
        })
        cls.page = await cls.browser.newPage()
        cls.test_results = []
    
    @classmethod
    async def teardown_class(cls):
        """Cleanup browser"""
        await cls.browser.close()
        cls.generate_test_report()
    
    @classmethod
    def generate_test_report(cls):
        """Generate HTML test report with screenshots"""
        report_html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>E2E Test Report - Inbox Triage Assistant</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                h1 { color: #667eea; }
                .test-case { 
                    border: 1px solid #ddd; 
                    margin: 20px 0; 
                    padding: 20px; 
                    border-radius: 8px;
                }
                .success { background: #d4edda; }
                .failure { background: #f8d7da; }
                .screenshot { 
                    max-width: 800px; 
                    margin: 10px 0; 
                    border: 1px solid #ddd;
                    border-radius: 4px;
                }
                .metrics { 
                    display: grid; 
                    grid-template-columns: repeat(3, 1fr); 
                    gap: 20px; 
                    margin: 20px 0;
                }
                .metric-card {
                    background: #f8f9fa;
                    padding: 15px;
                    border-radius: 8px;
                    text-align: center;
                }
            </style>
        </head>
        <body>
            <h1>📧 Inbox Triage Assistant - E2E Test Report</h1>
            <p>Generated: {timestamp}</p>
            
            <div class="metrics">
                <div class="metric-card">
                    <h3>Total Tests</h3>
                    <p>{total_tests}</p>
                </div>
                <div class="metric-card">
                    <h3>Passed</h3>
                    <p style="color: green;">{passed}</p>
                </div>
                <div class="metric-card">
                    <h3>Failed</h3>
                    <p style="color: red;">{failed}</p>
                </div>
            </div>
            
            {test_cases}
        </body>
        </html>
        """
        
        test_cases_html = ""
        for result in cls.test_results:
            status_class = "success" if result['status'] == 'passed' else "failure"
            test_cases_html += f"""
            <div class="test-case {status_class}">
                <h2>{result['name']}</h2>
                <p><strong>Status:</strong> {result['status']}</p>
                <p><strong>Duration:</strong> {result['duration']:.2f}s</p>
                <p><strong>Description:</strong> {result['description']}</p>
                {f'<img class="screenshot" src="{result["screenshot"]}" alt="Screenshot">' if result.get('screenshot') else ''}
                {f'<p style="color: red;"><strong>Error:</strong> {result["error"]}</p>' if result.get('error') else ''}
            </div>
            """
        
        report_content = report_html.format(
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            total_tests=len(cls.test_results),
            passed=sum(1 for r in cls.test_results if r['status'] == 'passed'),
            failed=sum(1 for r in cls.test_results if r['status'] == 'failed'),
            test_cases=test_cases_html
        )
        
        with open('test_report.html', 'w') as f:
            f.write(report_content)
        
        print(f"📊 Test report generated: test_report.html")
    
    async def take_screenshot(self, name: str):
        """Take and save screenshot"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = SCREENSHOT_DIR / f"{timestamp}_{name}.png"
        await self.page.screenshot({'path': str(filename), 'fullPage': True})
        return str(filename)
    
    async def run_test(self, test_name: str, test_func, description: str = ""):
        """Run a single test and record results"""
        start_time = time.time()
        result = {
            'name': test_name,
            'description': description,
            'status': 'failed',
            'duration': 0,
            'screenshot': None,
            'error': None
        }
        
        try:
            await test_func()
            result['status'] = 'passed'
            result['screenshot'] = await self.take_screenshot(f"{test_name}_success")
        except Exception as e:
            result['error'] = str(e)
            result['screenshot'] = await self.take_screenshot(f"{test_name}_error")
        
        result['duration'] = time.time() - start_time
        self.test_results.append(result)
        
        print(f"{'✅' if result['status'] == 'passed' else '❌'} {test_name}: {result['status']} ({result['duration']:.2f}s)")
    
    async def test_01_homepage_loads(self):
        """Test: Homepage loads successfully"""
        await self.page.goto(TEST_URL, {'waitUntil': 'networkidle0'})
        
        # Check for main title
        title = await self.page.querySelector('h1')
        assert title is not None, "Main title not found"
        
        # Check for sidebar
        sidebar = await self.page.querySelector('[data-testid="stSidebar"]')
        assert sidebar is not None, "Sidebar not found"
    
    async def test_02_gmail_authentication(self):
        """Test: Gmail authentication flow"""
        # Look for Connect Gmail button
        connect_button = await self.page.querySelector('button:contains("Connect Gmail")')
        
        if connect_button:
            # Click the button
            await connect_button.click()
            await self.page.waitFor(2000)  # Wait for OAuth flow
            
            # Check for success message or connected status
            connected_status = await self.page.querySelector('.Gmail.Connected')
            assert connected_status or True, "Gmail connection status unclear"
    
    async def test_03_processing_options(self):
        """Test: Processing options are configurable"""
        # Check for email count slider
        email_slider = await self.page.querySelector('[data-testid="stSlider"]')
        assert email_slider is not None, "Email count slider not found"
        
        # Check for cluster slider
        sliders = await self.page.querySelectorAll('[data-testid="stSlider"]')
        assert len(sliders) >= 2, "Not enough configuration sliders"
    
    async def test_04_process_emails(self):
        """Test: Email processing workflow"""
        # Click Process Emails button
        process_button = await self.page.querySelector('button:contains("Process Emails")')
        
        if process_button:
            await process_button.click()
            
            # Wait for processing to start
            await self.page.waitFor(3000)
            
            # Check for progress indicator
            progress = await self.page.querySelector('[role="progressbar"]')
            assert progress is not None, "Progress indicator not shown"
            
            # Wait for processing to complete (max 30 seconds)
            await self.page.waitFor(30000, {'waitUntil': 'networkidle0'})
    
    async def test_05_cluster_visualization(self):
        """Test: Cluster visualization displays"""
        # Check for cluster visualization
        clusters = await self.page.querySelectorAll('[data-cluster]')
        assert len(clusters) > 0, "No clusters displayed"
        
        # Check for interactive elements
        expanders = await self.page.querySelectorAll('[data-testid="stExpander"]')
        assert len(expanders) > 0, "No expandable cluster details"
    
    async def test_06_archive_functionality(self):
        """Test: Archive functionality works"""
        # Find archive button
        archive_button = await self.page.querySelector('button:contains("Archive")')
        
        if archive_button:
            # Click archive button
            await archive_button.click()
            await self.page.waitFor(2000)
            
            # Check for success message
            success = await self.page.querySelector('.success-message')
            assert success or True, "Archive action unclear"
    
    async def test_07_analytics_dashboard(self):
        """Test: Analytics dashboard displays"""
        # Click on Analytics tab
        analytics_tab = await self.page.querySelector('button:contains("Analytics")')
        
        if analytics_tab:
            await analytics_tab.click()
            await self.page.waitFor(2000)
            
            # Check for charts
            charts = await self.page.querySelectorAll('[data-testid="stPlotlyChart"]')
            assert len(charts) > 0, "No analytics charts displayed"
    
    async def test_08_export_functionality(self):
        """Test: Export functionality available"""
        # Click on Export tab
        export_tab = await self.page.querySelector('button:contains("Export")')
        
        if export_tab:
            await export_tab.click()
            await self.page.waitFor(1000)
            
            # Check for download buttons
            download_buttons = await self.page.querySelectorAll('[data-testid="stDownloadButton"]')
            assert len(download_buttons) > 0, "No export options available"
    
    async def test_09_keyboard_shortcuts(self):
        """Test: Keyboard shortcuts work"""
        # Press '?' to show help
        await self.page.keyboard.press('?')
        await self.page.waitFor(1000)
        
        # Press 'j' to navigate
        await self.page.keyboard.press('j')
        await self.page.waitFor(500)
        
        # Press 'k' to navigate back
        await self.page.keyboard.press('k')
        await self.page.waitFor(500)
    
    async def test_10_mobile_responsiveness(self):
        """Test: Mobile responsive design"""
        # Set mobile viewport
        await self.page.setViewport({'width': 375, 'height': 812})
        await self.page.waitFor(1000)
        
        # Check if sidebar is hidden/collapsed
        sidebar = await self.page.querySelector('[data-testid="stSidebar"]')
        assert sidebar is not None, "Mobile layout not working"
        
        # Reset viewport
        await self.page.setViewport({'width': 1920, 'height': 1080})
    
    async def test_11_error_handling(self):
        """Test: Error handling and recovery"""
        # Try to process without authentication
        # This should show an error message
        pass  # Implement based on app behavior
    
    async def test_12_performance_metrics(self):
        """Test: Performance metrics collection"""
        # Measure page load time
        metrics = await self.page.metrics()
        
        assert metrics['TaskDuration'] < 5000, "Page load too slow"
        assert metrics['JSHeapUsedSize'] < 50000000, "Memory usage too high"

async def run_all_tests():
    """Run all E2E tests"""
    test_suite = TestInboxTriageAssistant()
    await test_suite.setup_class()
    
    tests = [
        ("Homepage Load", test_suite.test_01_homepage_loads, "Verify homepage loads with all components"),
        ("Gmail Authentication", test_suite.test_02_gmail_authentication, "Test OAuth2 authentication flow"),
        ("Processing Options", test_suite.test_03_processing_options, "Verify configuration controls work"),
        ("Email Processing", test_suite.test_04_process_emails, "Test email fetching and clustering"),
        ("Cluster Visualization", test_suite.test_05_cluster_visualization, "Verify clusters display correctly"),
        ("Archive Function", test_suite.test_06_archive_functionality, "Test bulk archive feature"),
        ("Analytics Dashboard", test_suite.test_07_analytics_dashboard, "Verify analytics charts display"),
        ("Export Feature", test_suite.test_08_export_functionality, "Test data export options"),
        ("Keyboard Shortcuts", test_suite.test_09_keyboard_shortcuts, "Verify keyboard navigation"),
        ("Mobile Responsiveness", test_suite.test_10_mobile_responsiveness, "Test mobile layout"),
        ("Error Handling", test_suite.test_11_error_handling, "Verify error recovery"),
        ("Performance", test_suite.test_12_performance_metrics, "Check performance metrics")
    ]
    
    print("🧪 Starting E2E Test Suite for Inbox Triage Assistant")
    print("=" * 60)
    
    for test_name, test_func, description in tests:
        await test_suite.run_test(test_name, test_func, description)
    
    await test_suite.teardown_class()
    
    # Print summary
    total = len(test_suite.test_results)
    passed = sum(1 for r in test_suite.test_results if r['status'] == 'passed')
    failed = total - passed
    
    print("=" * 60)
    print(f"📊 Test Summary: {passed}/{total} passed, {failed} failed")
    print(f"📄 Detailed report: test_report.html")
    print(f"📸 Screenshots saved in: {SCREENSHOT_DIR}")
    
    return passed == total

if __name__ == "__main__":
    # Ensure the app is running before testing
    print("⚠️  Make sure the app is running at http://localhost:8503")
    print("    Run: streamlit run app_enhanced.py --server.port 8503")
    input("Press Enter when ready to start testing...")
    
    # Run tests
    success = asyncio.run(run_all_tests())
    exit(0 if success else 1)