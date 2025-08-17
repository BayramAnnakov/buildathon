const puppeteer = require('puppeteer');
const fs = require('fs');
const path = require('path');

// Configuration
const APP_URL = 'http://localhost:8560';
const SCREENSHOT_DIR = path.join(__dirname, 'screenshots');

// Ensure screenshot directory exists
if (!fs.existsSync(SCREENSHOT_DIR)) {
    fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
}

async function runTests() {
    let browser;
    let page;
    const testResults = [];
    
    try {
        console.log('🚀 Starting E2E Tests...\n');
        
        // Launch browser
        console.log('Launching browser...');
        browser = await puppeteer.launch({
            headless: false, // Run with visible browser for debugging
            executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', // Use system Chrome
            args: ['--no-sandbox', '--disable-setuid-sandbox'],
            defaultViewport: {
                width: 1920,
                height: 1080
            }
        });
        
        page = await browser.newPage();
        console.log('✅ Browser launched successfully\n');
        
        // Helper function to take screenshots
        async function takeScreenshot(name, description) {
            const filename = `${name}.png`;
            const filepath = path.join(SCREENSHOT_DIR, filename);
            await page.screenshot({ 
                path: filepath,
                fullPage: true 
            });
            
            testResults.push({
                name,
                description,
                filename,
                timestamp: new Date().toISOString()
            });
            
            console.log(`📸 Screenshot: ${filename} - ${description}`);
            return filepath;
        }
        
        // Test 1: Homepage
        console.log('\n🏠 Test 1: Homepage and Welcome Experience');
        await page.goto(APP_URL, { waitUntil: 'networkidle0', timeout: 30000 });
        await page.waitForTimeout(3000); // Wait for Streamlit
        
        const title = await page.title();
        console.log(`Page title: ${title}`);
        
        await takeScreenshot('01_homepage', 'Welcome screen with feature list');
        
        // Test responsive views
        await page.setViewport({ width: 768, height: 1024 });
        await takeScreenshot('02_homepage_tablet', 'Tablet view');
        
        await page.setViewport({ width: 375, height: 667 });
        await takeScreenshot('03_homepage_mobile', 'Mobile view');
        
        // Reset viewport
        await page.setViewport({ width: 1920, height: 1080 });
        
        // Test 2: Sample Data
        console.log('\n📊 Test 2: Sample Data Loading');
        
        // Click on sample data radio button
        const sampleDataLoaded = await page.evaluate(() => {
            const radios = Array.from(document.querySelectorAll('input[type="radio"]'));
            const sampleRadio = radios.find(r => {
                const label = r.parentElement?.parentElement?.textContent;
                return label && label.includes('Sample');
            });
            if (sampleRadio) {
                sampleRadio.click();
                return true;
            }
            return false;
        });
        
        if (sampleDataLoaded) {
            await page.waitForTimeout(1000);
            await takeScreenshot('04_sample_selected', 'Sample data option selected');
            
            // Try to load sample data
            const loadClicked = await page.evaluate(() => {
                const buttons = Array.from(document.querySelectorAll('button'));
                const loadBtn = buttons.find(btn => btn.textContent && btn.textContent.includes('Load Sample'));
                if (loadBtn) {
                    loadBtn.click();
                    return true;
                }
                return false;
            });
            
            if (loadClicked) {
                await page.waitForTimeout(2000);
                await takeScreenshot('05_sample_loaded', 'Sample data loaded');
            }
        }
        
        // Test 3: Graph Building
        console.log('\n🔨 Test 3: Knowledge Graph Building');
        
        const buildClicked = await page.evaluate(() => {
            const buttons = Array.from(document.querySelectorAll('button'));
            const buildBtn = buttons.find(btn => btn.textContent && btn.textContent.includes('Build Knowledge Graph'));
            if (buildBtn && !buildBtn.disabled) {
                buildBtn.click();
                return true;
            }
            return false;
        });
        
        if (buildClicked) {
            console.log('Building graph... (waiting 10 seconds)');
            await page.waitForTimeout(10000);
            await takeScreenshot('06_graph_built', 'Graph building complete');
        }
        
        // Test 4: Check for tabs
        console.log('\n📑 Test 4: Tab Navigation');
        
        const tabs = await page.evaluate(() => {
            const tabElements = Array.from(document.querySelectorAll('[role="tab"]'));
            return tabElements.map(tab => tab.textContent);
        });
        
        console.log('Found tabs:', tabs);
        
        if (tabs.length > 0) {
            await takeScreenshot('07_tabs_visible', 'Tab navigation available');
            
            // Try to click on different tabs
            for (let i = 0; i < Math.min(tabs.length, 3); i++) {
                const tabClicked = await page.evaluate((index) => {
                    const tabElements = Array.from(document.querySelectorAll('[role="tab"]'));
                    if (tabElements[index]) {
                        tabElements[index].click();
                        return tabElements[index].textContent;
                    }
                    return null;
                }, i);
                
                if (tabClicked) {
                    await page.waitForTimeout(2000);
                    await takeScreenshot(`08_tab_${i}`, `Tab: ${tabClicked}`);
                }
            }
        }
        
        // Test 5: UI Elements
        console.log('\n🎨 Test 5: UI Elements Check');
        
        const uiElements = await page.evaluate(() => {
            return {
                buttons: document.querySelectorAll('button').length,
                inputs: document.querySelectorAll('input').length,
                selects: document.querySelectorAll('select').length,
                textareas: document.querySelectorAll('textarea').length
            };
        });
        
        console.log('UI Elements found:', uiElements);
        
        // Test 6: Accessibility
        console.log('\n♿ Test 6: Basic Accessibility Check');
        
        const ariaElements = await page.evaluate(() => {
            return document.querySelectorAll('[aria-label], [role]').length;
        });
        
        console.log(`Found ${ariaElements} elements with ARIA attributes`);
        
        // Save test results
        fs.writeFileSync(
            path.join(SCREENSHOT_DIR, 'test_results.json'),
            JSON.stringify(testResults, null, 2)
        );
        
        console.log('\n✅ All tests completed!');
        console.log(`📸 ${testResults.length} screenshots captured`);
        console.log(`📁 Results saved to ${SCREENSHOT_DIR}`);
        
    } catch (error) {
        console.error('\n❌ Test failed:', error);
    } finally {
        if (browser) {
            await browser.close();
            console.log('\n🔒 Browser closed');
        }
    }
}

// Run the tests
runTests().catch(console.error);