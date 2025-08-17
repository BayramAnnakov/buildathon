const puppeteer = require('puppeteer');
const fs = require('fs');
const path = require('path');

// Configuration
const APP_URL = 'http://localhost:8560';
const SCREENSHOT_DIR = path.join(__dirname, 'screenshots');
const TIMEOUT = 60000;

// Ensure screenshot directory exists
if (!fs.existsSync(SCREENSHOT_DIR)) {
    fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
}

describe('Universal Knowledge Graph Builder - E2E Tests', () => {
    let browser;
    let page;
    let testResults = [];

    beforeAll(async () => {
        try {
            browser = await puppeteer.launch({
                headless: 'new', // Use new headless mode
                args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
                defaultViewport: {
                    width: 1920,
                    height: 1080
                }
            });
            page = await browser.newPage();
            
            // Set longer timeout for Streamlit apps
            page.setDefaultTimeout(TIMEOUT);
            page.setDefaultNavigationTimeout(TIMEOUT);
            
            console.log('✅ Browser launched successfully');
        } catch (error) {
            console.error('❌ Failed to launch browser:', error);
            throw error;
        }
    }, 120000);

    afterAll(async () => {
        // Save test results
        if (testResults.length > 0) {
            fs.writeFileSync(
                path.join(SCREENSHOT_DIR, 'test_results.json'),
                JSON.stringify(testResults, null, 2)
            );
        }
        
        if (browser) {
            await browser.close();
            console.log('✅ Browser closed');
        }
    });

    async function takeScreenshot(name, description) {
        const filename = `${Date.now()}_${name}.png`;
        const filepath = path.join(SCREENSHOT_DIR, filename);
        await page.screenshot({ 
            path: filepath,
            fullPage: true 
        });
        
        testResults.push({
            name,
            description,
            filename,
            timestamp: new Date().toISOString(),
            viewport: await page.viewport()
        });
        
        console.log(`📸 Screenshot saved: ${filename} - ${description}`);
        return filepath;
    }

    async function waitForStreamlit() {
        // Wait for Streamlit to fully load - use a more generic selector
        try {
            await page.waitForSelector('div', { timeout: 10000 });
            await page.waitForTimeout(2000); // Additional wait for components
        } catch (error) {
            console.error('Failed to wait for Streamlit:', error);
            throw error;
        }
    }

    test('1. Homepage and Welcome Experience', async () => {
        console.log('🏠 Testing Homepage...');
        await page.goto(APP_URL, { waitUntil: 'networkidle0', timeout: 30000 });
        await waitForStreamlit();
        
        // Check if page loaded
        const title = await page.title();
        console.log('Page title:', title);
        expect(title).toBeTruthy();
        
        // Check if welcome screen is displayed
        const welcomeText = await page.evaluate(() => {
            const elements = Array.from(document.querySelectorAll('h2'));
            const welcomeEl = elements.find(el => el.textContent && el.textContent.includes('Welcome'));
            return welcomeEl ? welcomeEl.textContent : 'No welcome text found';
        });
        
        console.log('Welcome text:', welcomeText);
        
        await takeScreenshot('01_homepage', 'Welcome screen with feature list');
        
        // Test responsive design
        await page.setViewport({ width: 768, height: 1024 });
        await takeScreenshot('02_homepage_tablet', 'Tablet view of welcome screen');
        
        await page.setViewport({ width: 375, height: 667 });
        await takeScreenshot('03_homepage_mobile', 'Mobile view of welcome screen');
        
        // Reset viewport
        await page.setViewport({ width: 1920, height: 1080 });
    }, 60000);

    test('2. Sample Data Loading Flow', async () => {
        console.log('📊 Testing Sample Data Loading...');
        
        // Click on "Use Sample Data" radio button
        await page.evaluate(() => {
            const radios = Array.from(document.querySelectorAll('input[type="radio"]'));
            const sampleRadio = radios.find(r => {
                const label = r.parentElement?.parentElement?.textContent;
                return label && label.includes('Sample');
            });
            if (sampleRadio) sampleRadio.click();
        });
        
        await page.waitForTimeout(1000);
        await takeScreenshot('04_sample_data_selected', 'Sample data option selected');
        
        // Click "Load Sample Data" button
        const loadButton = await page.evaluateHandle(() => {
            const buttons = Array.from(document.querySelectorAll('button'));
            return buttons.find(btn => btn.textContent.includes('Load Sample'));
        });
        
        if (loadButton) {
            await loadButton.click();
            await page.waitForTimeout(2000);
            await takeScreenshot('05_sample_loaded', 'Sample data loaded confirmation');
        }
        
        // Click "Build Knowledge Graph" button
        const buildButton = await page.evaluateHandle(() => {
            const buttons = Array.from(document.querySelectorAll('button'));
            return buttons.find(btn => btn.textContent.includes('Build Knowledge Graph'));
        });
        
        if (buildButton) {
            await buildButton.click();
            
            // Wait for processing to start
            await page.waitForTimeout(3000);
            await takeScreenshot('06_building_graph', 'Graph building in progress');
            
            // Wait for graph to complete (max 30 seconds)
            await page.waitForFunction(
                () => {
                    const tabs = document.querySelectorAll('[role="tab"]');
                    return tabs.length > 0;
                },
                { timeout: 30000 }
            );
            
            await takeScreenshot('07_graph_complete', 'Graph building complete');
        }
    });

    test('3. 2D Knowledge Graph Visualization', async () => {
        console.log('🗺️ Testing 2D Visualization...');
        
        // Click on Knowledge Graph tab (should be selected by default)
        const graphTab = await page.evaluateHandle(() => {
            const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
            return tabs.find(tab => tab.textContent.includes('Knowledge Graph'));
        });
        
        if (graphTab) {
            await graphTab.click();
            await page.waitForTimeout(3000);
            await takeScreenshot('08_2d_graph', '2D Knowledge Graph visualization');
        }
        
        // Test filters
        const filterSelects = await page.$$('[data-baseweb="select"]');
        if (filterSelects.length > 0) {
            // Interact with first filter
            await filterSelects[0].click();
            await page.waitForTimeout(1000);
            await takeScreenshot('09_filter_dropdown', 'Filter dropdown open');
            
            // Close dropdown
            await page.keyboard.press('Escape');
        }
    });

    test('4. 3D Visualization', async () => {
        console.log('🎮 Testing 3D Visualization...');
        
        // Click on 3D Visualization tab
        const viz3dTab = await page.evaluateHandle(() => {
            const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
            return tabs.find(tab => tab.textContent.includes('3D'));
        });
        
        if (viz3dTab) {
            await viz3dTab.click();
            await page.waitForTimeout(3000);
            await takeScreenshot('10_3d_graph', '3D Graph visualization');
            
            // Look for rotation button
            const rotateButton = await page.evaluateHandle(() => {
                const buttons = Array.from(document.querySelectorAll('button'));
                return buttons.find(btn => btn.textContent.includes('Rotate'));
            });
            
            if (rotateButton) {
                await rotateButton.click();
                await page.waitForTimeout(2000);
                await takeScreenshot('11_3d_rotating', '3D Graph rotating');
            }
        }
    });

    test('5. Story Mode', async () => {
        console.log('📖 Testing Story Mode...');
        
        // Click on Story Mode tab
        const storyTab = await page.evaluateHandle(() => {
            const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
            return tabs.find(tab => tab.textContent.includes('Story'));
        });
        
        if (storyTab) {
            await storyTab.click();
            await page.waitForTimeout(2000);
            await takeScreenshot('12_story_mode', 'Story Mode analysis');
        }
    });

    test('6. Q&A Interface', async () => {
        console.log('💬 Testing Q&A Interface...');
        
        // Click on Q&A tab
        const qaTab = await page.evaluateHandle(() => {
            const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
            return tabs.find(tab => tab.textContent.includes('Q&A'));
        });
        
        if (qaTab) {
            await qaTab.click();
            await page.waitForTimeout(2000);
            await takeScreenshot('13_qa_interface', 'Q&A interface with suggestions');
            
            // Try clicking a suggested question
            const suggestedButtons = await page.$$('button[key^="sugg_"]');
            if (suggestedButtons.length > 0) {
                await suggestedButtons[0].click();
                await page.waitForTimeout(3000);
                await takeScreenshot('14_qa_answer', 'Q&A answer displayed');
            }
            
            // Try custom question
            const questionInput = await page.$('input[placeholder*="question"]');
            if (questionInput) {
                await questionInput.type('What are the main concepts in this graph?');
                await page.keyboard.press('Enter');
                await page.waitForTimeout(3000);
                await takeScreenshot('15_qa_custom', 'Custom question answered');
            }
        }
    });

    test('7. Analytics Dashboard', async () => {
        console.log('📈 Testing Analytics...');
        
        // Click on Analytics tab
        const analyticsTab = await page.evaluateHandle(() => {
            const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
            return tabs.find(tab => tab.textContent.includes('Analytics'));
        });
        
        if (analyticsTab) {
            await analyticsTab.click();
            await page.waitForTimeout(2000);
            await takeScreenshot('16_analytics', 'Analytics dashboard');
        }
    });

    test('8. Performance Metrics', async () => {
        console.log('⚡ Capturing Performance Metrics...');
        
        // Scroll to top to see metrics
        await page.evaluate(() => window.scrollTo(0, 0));
        await page.waitForTimeout(1000);
        
        // Capture metrics
        const metrics = await page.evaluate(() => {
            const metricElements = Array.from(document.querySelectorAll('[data-testid="metric-container"]'));
            return metricElements.map(el => {
                const label = el.querySelector('[data-testid="stMetricLabel"]')?.textContent;
                const value = el.querySelector('[data-testid="stMetricValue"]')?.textContent;
                return { label, value };
            });
        });
        
        console.log('Metrics captured:', metrics);
        await takeScreenshot('17_metrics', 'Performance metrics display');
    });

    test('9. Error States and Edge Cases', async () => {
        console.log('❌ Testing Error Handling...');
        
        // Test with no data loaded
        await page.reload();
        await waitForStreamlit();
        
        // Try to access tabs without data
        const tabs = await page.$$('[role="tab"]');
        if (tabs.length === 0) {
            await takeScreenshot('18_no_data_state', 'Empty state - no data loaded');
        }
        
        // Test file upload with wrong format (simulate)
        const fileInput = await page.$('input[type="file"]');
        if (fileInput) {
            // Note: Can't actually upload non-existent file in Puppeteer
            await takeScreenshot('19_file_upload', 'File upload interface');
        }
    });

    test('10. Multi-Document Comparison', async () => {
        console.log('📚 Testing Multi-Document Features...');
        
        // Select multiple documents option
        await page.evaluate(() => {
            const radios = Array.from(document.querySelectorAll('input[type="radio"]'));
            const multiRadio = radios.find(r => {
                const label = r.parentElement?.parentElement?.textContent;
                return label && label.includes('Multiple');
            });
            if (multiRadio) multiRadio.click();
        });
        
        await page.waitForTimeout(1000);
        await takeScreenshot('20_multi_doc', 'Multi-document interface');
    });

    test('11. Accessibility Check', async () => {
        console.log('♿ Testing Accessibility...');
        
        // Check for ARIA labels
        const ariaLabels = await page.evaluate(() => {
            const elements = Array.from(document.querySelectorAll('[aria-label], [role]'));
            return elements.length;
        });
        
        console.log(`Found ${ariaLabels} elements with ARIA attributes`);
        
        // Test keyboard navigation
        await page.keyboard.press('Tab');
        await page.keyboard.press('Tab');
        await page.keyboard.press('Tab');
        await takeScreenshot('21_keyboard_nav', 'Keyboard navigation focus');
        
        // Check color contrast (visual inspection needed)
        await page.evaluate(() => {
            document.body.style.filter = 'grayscale(100%)';
        });
        await takeScreenshot('22_grayscale', 'Grayscale mode for contrast check');
        
        // Reset filter
        await page.evaluate(() => {
            document.body.style.filter = 'none';
        });
    });

    test('12. Final State Documentation', async () => {
        console.log('📷 Final Documentation...');
        
        // Take final full-page screenshot
        await page.evaluate(() => window.scrollTo(0, 0));
        await takeScreenshot('23_final_full', 'Final state - full application');
        
        // Generate summary
        const summary = {
            totalTests: 12,
            screenshotsTaken: testResults.length,
            timestamp: new Date().toISOString(),
            viewportsTested: ['Desktop (1920x1080)', 'Tablet (768x1024)', 'Mobile (375x667)']
        };
        
        fs.writeFileSync(
            path.join(SCREENSHOT_DIR, 'test_summary.json'),
            JSON.stringify(summary, null, 2)
        );
        
        console.log('✅ All tests completed!');
        console.log(`📸 ${testResults.length} screenshots captured`);
    });
});