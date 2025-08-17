const puppeteer = require('puppeteer');

const APP_URL = 'http://localhost:8560';

describe('Simple Test', () => {
    let browser;
    let page;

    beforeAll(async () => {
        console.log('Launching browser...');
        browser = await puppeteer.launch({
            headless: true,
            args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
        });
        page = await browser.newPage();
        console.log('Browser launched successfully');
    }, 30000);

    afterAll(async () => {
        if (browser) {
            await browser.close();
        }
    });

    test('Can load homepage', async () => {
        console.log('Navigating to:', APP_URL);
        await page.goto(APP_URL, { waitUntil: 'networkidle0', timeout: 30000 });
        
        // Wait for Streamlit to load
        await page.waitForSelector('div', { timeout: 10000 });
        
        const title = await page.title();
        console.log('Page title:', title);
        
        expect(title).toBeTruthy();
        
        // Take a screenshot
        await page.screenshot({ path: 'test_homepage.png' });
        console.log('Screenshot saved: test_homepage.png');
    }, 60000);
});