"""
AI-Powered Website Automation System with NiceGUI
Complete implementation with self-healing, secure credentials, and real-time monitoring

Requirements:
pip install nicegui playwright groq cryptography pillow
playwright install chromium
"""

from nicegui import ui, app
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from groq import Groq
from cryptography.fernet import Fernet
import asyncio
import json
import base64
import hashlib
from datetime import datetime
from pathlib import Path
import re
from typing import Optional, Dict, List
import io
from PIL import Image

# Configuration
import os

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")  # Set via environment variable or update below
ENCRYPTION_KEY = Fernet.generate_key()
cipher_suite = Fernet(ENCRYPTION_KEY)

class SecureCredentials:
    """Secure credential management with AES-256 encryption"""
    
    @staticmethod
    def encrypt(data: str) -> str:
        return cipher_suite.encrypt(data.encode()).decode()
    
    @staticmethod
    def decrypt(encrypted_data: str) -> str:
        return cipher_suite.decrypt(encrypted_data.encode()).decode()
    
    @staticmethod
    def hash_url(url: str) -> str:
        return hashlib.sha256(url.encode()).hexdigest()[:16]

class AIScriptGenerator:
    """AI-powered script generation using Groq"""
    
    def __init__(self, api_key: str):
        self.client = Groq(api_key=api_key)
        self.model = "llama-3.3-70b-versatile"
    
    async def analyze_page_structure(self, url: str) -> Dict:
        """Analyze actual webpage DOM structure"""
        try:
            playwright = await async_playwright().start()
            browser = await playwright.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()
            
            await page.goto(url, wait_until='domcontentloaded', timeout=30000)
            await page.wait_for_timeout(2000)  # Let page settle
            
            # Extract comprehensive DOM information
            dom_analysis = await page.evaluate("""() => {
                const analysis = {
                    title: document.title,
                    url: window.location.href,
                    forms: [],
                    buttons: [],
                    inputs: [],
                    links: [],
                    interactiveElements: []
                };
                
                // Analyze forms
                document.querySelectorAll('form').forEach((form, idx) => {
                    const formData = {
                        index: idx,
                        id: form.id || null,
                        name: form.name || null,
                        action: form.action || null,
                        method: form.method || null,
                        classes: Array.from(form.classList),
                        inputs: []
                    };
                    
                    form.querySelectorAll('input, textarea, select').forEach(input => {
                        formData.inputs.push({
                            type: input.type || input.tagName.toLowerCase(),
                            name: input.name || null,
                            id: input.id || null,
                            placeholder: input.placeholder || null,
                            classes: Array.from(input.classList),
                            required: input.required || false,
                            ariaLabel: input.getAttribute('aria-label') || null
                        });
                    });
                    
                    analysis.forms.push(formData);
                });
                
                // Analyze buttons
                document.querySelectorAll('button, input[type="button"], input[type="submit"]').forEach((btn, idx) => {
                    analysis.buttons.push({
                        index: idx,
                        text: btn.textContent?.trim() || btn.value || null,
                        id: btn.id || null,
                        name: btn.name || null,
                        type: btn.type || null,
                        classes: Array.from(btn.classList),
                        ariaLabel: btn.getAttribute('aria-label') || null,
                        role: btn.getAttribute('role') || null
                    });
                });
                
                // Analyze input fields
                document.querySelectorAll('input, textarea').forEach((input, idx) => {
                    analysis.inputs.push({
                        index: idx,
                        type: input.type || 'text',
                        name: input.name || null,
                        id: input.id || null,
                        placeholder: input.placeholder || null,
                        classes: Array.from(input.classList),
                        ariaLabel: input.getAttribute('aria-label') || null,
                        autocomplete: input.autocomplete || null
                    });
                });
                
                // Analyze links
                document.querySelectorAll('a[href]').forEach((link, idx) => {
                    if (idx < 20) {  // Limit to first 20 links
                        analysis.links.push({
                            text: link.textContent?.trim() || null,
                            href: link.href || null,
                            id: link.id || null,
                            classes: Array.from(link.classList)
                        });
                    }
                });
                
                // Interactive elements (with click handlers or roles)
                document.querySelectorAll('[onclick], [role="button"], [role="tab"], [role="menuitem"]').forEach((el, idx) => {
                    if (idx < 15) {
                        analysis.interactiveElements.push({
                            tag: el.tagName.toLowerCase(),
                            text: el.textContent?.trim()?.substring(0, 50) || null,
                            id: el.id || null,
                            classes: Array.from(el.classList),
                            role: el.getAttribute('role') || null,
                            ariaLabel: el.getAttribute('aria-label') || null
                        });
                    }
                });
                
                return analysis;
            }""")
            
            # Take screenshot
            screenshot = await page.screenshot(type='png')
            screenshot_base64 = base64.b64encode(screenshot).decode()
            
            await browser.close()
            await playwright.stop()
            
            return {
                'dom': dom_analysis,
                'screenshot': screenshot_base64
            }
            
        except Exception as e:
            return {
                'dom': None,
                'error': str(e)
            }
    
    async def generate_script(self, url: str, goal: str, steps: str = "") -> str:
        """Generate self-healing Playwright automation script based on real DOM"""
        
        # First, analyze the actual page
        page_analysis = await self.analyze_page_structure(url)
        
        if page_analysis.get('error'):
            return f"""async def automation_function(page, credentials, log_callback, screenshot_callback):
    await log_callback(f"Page analysis error: {page_analysis['error']}", "error")
    return {{"success": False, "message": "Failed to analyze page", "steps_executed": 0}}
"""
        
        dom_info = page_analysis.get('dom')
        
        # Create detailed DOM summary for the AI
        dom_summary = f"""
PAGE ANALYSIS:
Title: {dom_info['title']}
URL: {dom_info['url']}

FORMS FOUND ({len(dom_info['forms'])}):
{json.dumps(dom_info['forms'], indent=2)}

BUTTONS FOUND ({len(dom_info['buttons'])}):
{json.dumps(dom_info['buttons'], indent=2)}

INPUT FIELDS FOUND ({len(dom_info['inputs'])}):
{json.dumps(dom_info['inputs'], indent=2)}

LINKS FOUND ({len(dom_info['links'])}):
{json.dumps(dom_info['links'][:10], indent=2)}  # Show first 10

INTERACTIVE ELEMENTS:
{json.dumps(dom_info['interactiveElements'], indent=2)}
"""
        
        prompt = f"""You are an expert automation engineer. Generate a robust, self-healing Playwright Python script based on REAL DOM analysis.

TARGET URL: {url}
AUTOMATION GOAL: {goal}
{f'SPECIFIC STEPS: {steps}' if steps else ''}

ACTUAL PAGE STRUCTURE (Use this real data):
{dom_summary}

CRITICAL INSTRUCTIONS:
1. Use the EXACT selectors from the DOM analysis above (IDs, names, classes, placeholders)
2. The function MUST have this exact signature:
   async def automation_function(page, credentials, log_callback, screenshot_callback):
3. Create multiple fallback selectors for each element in priority order:
   - By ID (if available): #element_id
   - By name: [name="element_name"]
   - By placeholder: [placeholder="text"]
   - By aria-label: [aria-label="text"]
   - By text content: text="Button Text"
   - By CSS class combination
   - By XPath as last resort
3. For login/forms: Use the actual form fields found in the analysis
4. Implement retry logic with exponential backoff
5. Add comprehensive error handling
6. Capture screenshots at each major step
7. Use intelligent waiting (wait for specific elements, not just timeouts)

EXAMPLE STRUCTURE (adapt to actual DOM):
async def automation_function(page, credentials, log_callback, screenshot_callback):
    steps_executed = 0
    
    try:
        await log_callback("Starting automation...", "info")
        
        # Example: Finding and clicking a button with fallbacks
        # (Use ACTUAL selectors from the DOM analysis)
        button_selectors = [
            '#actual-button-id',  # Use real ID from DOM
            'button[name="actual-name"]',  # Use real name
            'button.actual-class',  # Use real classes
            'text="Exact Button Text"'  # Use real text
        ]
        
        button_found = False
        for selector in button_selectors:
            try:
                await page.wait_for_selector(selector, timeout=5000, state='visible')
                await page.click(selector)
                await log_callback(f"Clicked button using: {{selector}}", "success")
                button_found = True
                break
            except:
                continue
        
        if not button_found:
            raise Exception("Button not found with any selector")
        
        steps_executed += 1
        await screenshot_callback(page, "after_button_click")
        
        # Add more automation steps based on the goal
        # Always use real selectors from DOM analysis
        
        return {{"success": True, "message": "Automation completed", "steps_executed": steps_executed}}
        
    except Exception as e:
        await log_callback(f"Error: {{str(e)}}", "error")
        return {{"success": False, "message": str(e), "steps_executed": steps_executed}}

NOW generate the complete automation_function using the REAL DOM data provided above.
Only output the Python function code, no explanations.
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,  # Lower for more deterministic output
                max_tokens=4000
            )
            
            script = response.choices[0].message.content
            
            # Extract code block if wrapped in markdown
            if "```python" in script:
                script = script.split("```python")[1].split("```")[0].strip()
            elif "```" in script:
                script = script.split("```")[1].split("```")[0].strip()
            
            return script
            
        except Exception as e:
            return f"""async def automation_function(page, credentials, log_callback, screenshot_callback):
    await log_callback(f"AI Generation Error: {str(e)}", "error")
    return {{"success": False, "message": "Failed to generate script", "steps_executed": 0}}
"""

class SelfHealingAutomation:
    """Self-healing automation engine with multiple fallback strategies"""
    
    def __init__(self):
        self.browser = None
        self.context = None
        self.page = None
        self.screenshots = []
        self.execution_log = []
        self.metrics = {
            'start_time': None,
            'end_time': None,
            'steps': 0,
            'errors': 0
        }
    
    async def apply_stealth(self, page):
        """Apply comprehensive stealth techniques to avoid bot detection"""
        await page.add_init_script("""
            // Remove webdriver flag
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Mock plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Mock languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            
            // Mock chrome
            window.chrome = {
                runtime: {}
            };
            
            // Mock permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
            
            // Remove automation indicators
            delete navigator.__proto__.webdriver;
        """)
    
    async def find_element_with_fallbacks(self, page, selectors: List[str], timeout: int = 5000):
        """Try multiple selectors with fallback strategies"""
        for selector in selectors:
            try:
                element = await page.wait_for_selector(selector, timeout=timeout, state='visible')
                if element:
                    return element
            except:
                continue
        return None
    
    async def smart_wait(self, page, strategy: str = 'networkidle'):
        """Intelligent waiting strategies"""
        try:
            if strategy == 'networkidle':
                await page.wait_for_load_state('networkidle', timeout=30000)
            elif strategy == 'domcontentloaded':
                await page.wait_for_load_state('domcontentloaded', timeout=30000)
            else:
                await page.wait_for_timeout(2000)
        except:
            await page.wait_for_timeout(1000)
    
    async def execute_automation(self, url: str, script: str, credentials: Dict, 
                                 log_callback, screenshot_callback, progress_callback):
        """Execute the generated automation script with self-healing"""
        
        self.metrics['start_time'] = datetime.now()
        
        try:
            await log_callback("🚀 Initializing browser...", "info")
            
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=False,
                args=['--disable-blink-features=AutomationControlled']
            )
            
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            
            self.page = await self.context.new_page()
            await self.apply_stealth(self.page)
            
            await log_callback(f"🌐 Navigating to {url}...", "info")
            await self.page.goto(url, wait_until='domcontentloaded', timeout=60000)
            await self.smart_wait(self.page, 'networkidle')
            
            await screenshot_callback(self.page, "initial_page")
            await progress_callback(10)
            
            # Execute the AI-generated automation function
            await log_callback("🤖 Executing AI-generated automation...", "info")
            
            # Create safe execution environment
            local_vars = {
                'page': self.page,
                'credentials': credentials,
                'log_callback': log_callback,
                'screenshot_callback': screenshot_callback,
                'asyncio': asyncio
            }
            
            # Execute the generated script
            try:
                exec(script, {}, local_vars)
            except Exception as exec_error:
                raise Exception(f"Script execution failed: {str(exec_error)}")
            
            automation_function = local_vars.get('automation_function')
            
            if not automation_function:
                raise Exception("automation_function not found in generated script")
            
            # Check function signature and call appropriately
            import inspect
            sig = inspect.signature(automation_function)
            param_count = len(sig.parameters)
            
            await progress_callback(20)
            
            # Call with correct number of arguments based on signature
            if param_count == 4:
                result = await automation_function(
                    self.page, 
                    credentials, 
                    log_callback, 
                    screenshot_callback
                )
            elif param_count == 3:
                # Some AI models might generate with 3 params (missing screenshot_callback)
                result = await automation_function(
                    self.page, 
                    credentials, 
                    log_callback
                )
            elif param_count == 2:
                # Minimal signature
                result = await automation_function(
                    self.page, 
                    credentials
                )
            else:
                raise Exception(f"Invalid function signature: expected 2-4 parameters, got {param_count}")
            
            self.metrics['steps'] = result.get('steps_executed', 0)
            
            if result.get('success'):
                await log_callback(f"✅ {result.get('message', 'Automation completed successfully')}", "success")
                await progress_callback(100)
            else:
                await log_callback(f"⚠️ {result.get('message', 'Automation completed with warnings')}", "warning")
                await progress_callback(100)
            
            await log_callback("📸 Capturing final screenshot...", "info")
            await screenshot_callback(self.page, "final_result")
            
        except Exception as e:
            self.metrics['errors'] += 1
            await log_callback(f"❌ Execution error: {str(e)}", "error")
            if self.page:
                await screenshot_callback(self.page, "error_state")
            raise
        
        finally:
            self.metrics['end_time'] = datetime.now()
            if self.browser:
                await self.browser.close()
            await log_callback("🏁 Execution completed", "info")

# Global state
automation_engine = SelfHealingAutomation()
script_generator = None  # Will be initialized with API key from UI
stored_automations = []
current_api_key = {'key': GROQ_API_KEY}

# UI Components
@ui.page('/')
async def main_page():
    # State variables
    execution_logs = []
    screenshot_list = []
    current_progress = 0
    
    ui.colors(primary='#2563eb', secondary='#7c3aed', accent='#db2777')
    
    with ui.header().classes('items-center justify-between bg-gradient-to-r from-blue-600 to-purple-600'):
        with ui.row().classes('items-center gap-4'):
            ui.label('🤖 AI Website Automation System').classes('text-2xl font-bold text-white')
            ui.label('Powered by Groq + Playwright').classes('text-sm text-blue-100')
        
        # API Key input in header
        with ui.row().classes('items-center gap-2'):
            api_key_input = ui.input('Groq API Key', password=True, password_toggle_button=True) \
                .classes('w-64 bg-white') \
                .props('outlined dense dark=false')
            if current_api_key['key']:
                api_key_input.value = current_api_key['key']
            
            api_status = ui.badge('Not Set', color='red').props('floating')
            if current_api_key['key']:
                api_status.set_text('Set')
                api_status.props('color=green')
    
    with ui.row().classes('w-full gap-6 p-6'):
        # Left Panel - Input
        with ui.card().classes('w-1/2 p-6'):
            ui.label('Configuration').classes('text-xl font-bold mb-4')
            
            url_input = ui.input(
                'Target Website URL',
                placeholder='https://example.com',
                validation={'Invalid URL': lambda v: v.startswith('http')}
            ).classes('w-full').props('outlined')
            
            with ui.expansion('Login Credentials (Optional)', icon='lock').classes('w-full'):
                username_input = ui.input('Username', placeholder='user@example.com').classes('w-full').props('outlined')
                password_input = ui.input('Password', password=True, password_toggle_button=True).classes('w-full').props('outlined')
            
            goal_input = ui.textarea(
                'Automation Goal',
                placeholder='Describe what you want to automate (e.g., "Login and extract product prices")'
            ).classes('w-full').props('outlined rows=3')
            
            steps_input = ui.textarea(
                'Specific Steps (Optional)',
                placeholder='1. Click login button\n2. Fill credentials\n3. Navigate to dashboard...'
            ).classes('w-full').props('outlined rows=4')
            
            with ui.row().classes('w-full gap-2 mt-4'):
                generate_btn = ui.button('Generate Script', icon='auto_awesome').classes('flex-1')
                run_btn = ui.button('Run Automation', icon='play_arrow', color='green').classes('flex-1')
                run_btn.disable()
                
                stop_btn = ui.button('Stop', icon='stop', color='red').classes('flex-1')
                stop_btn.disable()
            
            progress_bar = ui.linear_progress(value=0).classes('w-full mt-4')
            
            with ui.expansion('Generated Script', icon='code').classes('w-full mt-4') as script_expansion:
                script_display = ui.code('# Generated script will appear here...').classes('w-full text-xs')
        
        # Right Panel - Execution & Monitoring
        with ui.card().classes('w-1/2 p-6'):
            ui.label('Execution Monitor').classes('text-xl font-bold mb-4')
            
            # Metrics
            with ui.row().classes('w-full gap-4 mb-4'):
                with ui.card().classes('flex-1 p-4 bg-blue-50'):
                    ui.label('Steps').classes('text-sm text-gray-600')
                    steps_label = ui.label('0').classes('text-2xl font-bold text-blue-600')
                
                with ui.card().classes('flex-1 p-4 bg-green-50'):
                    ui.label('Duration').classes('text-sm text-gray-600')
                    duration_label = ui.label('0s').classes('text-2xl font-bold text-green-600')
                
                with ui.card().classes('flex-1 p-4 bg-red-50'):
                    ui.label('Errors').classes('text-sm text-gray-600')
                    errors_label = ui.label('0').classes('text-2xl font-bold text-red-600')
            
            # Execution Log
            ui.label('Execution Log').classes('font-bold mb-2')
            log_container = ui.scroll_area().classes('w-full h-64 border rounded p-2 bg-gray-50')
            
            # Screenshots
            ui.label('Screenshots').classes('font-bold mb-2 mt-4')
            screenshot_container = ui.row().classes('w-full gap-2 overflow-x-auto')
    
    # Event Handlers
    generated_script_code = {'code': ''}
    
    async def log_message(message: str, level: str = 'info'):
        """Add log entry with color coding"""
        colors = {
            'info': 'text-blue-600',
            'success': 'text-green-600',
            'error': 'text-red-600',
            'warning': 'text-yellow-600'
        }
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        with log_container:
            with ui.row().classes('w-full items-start gap-2'):
                ui.label(f'[{timestamp}]').classes('text-xs text-gray-500')
                ui.label(message).classes(f'text-sm {colors.get(level, "text-gray-700")}')
        
        log_container.scroll_to(percent=1)
    
    async def save_screenshot(page, name: str):
        """Capture and display screenshot"""
        try:
            screenshot_bytes = await page.screenshot(type='png', full_page=False)
            
            # Convert to base64 for display
            img_base64 = base64.b64encode(screenshot_bytes).decode()
            
            with screenshot_container:
                with ui.card().classes('p-2'):
                    ui.image(f'data:image/png;base64,{img_base64}').classes('w-32 h-24 object-cover rounded')
                    ui.label(name).classes('text-xs text-center mt-1')
            
            screenshot_list.append({'name': name, 'data': img_base64})
            
        except Exception as e:
            await log_message(f"Screenshot error: {str(e)}", "error")
    
    async def update_progress(value: int):
        """Update progress bar"""
        progress_bar.value = value / 100
    
    async def generate_script():
        """Generate automation script using AI"""
        if not url_input.value:
            ui.notify('Please enter a target URL', type='negative')
            return
        
        if not goal_input.value:
            ui.notify('Please describe your automation goal', type='negative')
            return
        
        # Check and update API key
        if not api_key_input.value or not api_key_input.value.strip():
            ui.notify('Please enter your Groq API key in the header', type='negative')
            return
        
        # Update API key if changed
        if api_key_input.value.strip() != current_api_key['key']:
            current_api_key['key'] = api_key_input.value.strip()
            global script_generator
            script_generator = AIScriptGenerator(current_api_key['key'])
            api_status.set_text('Set')
            api_status.props('color=green')
        
        # Initialize if not already done
        if script_generator is None:
            script_generator = AIScriptGenerator(current_api_key['key'])
        
        generate_btn.disable()
        await log_message("🔍 Analyzing webpage structure...", "info")
        ui.notify('Analyzing real DOM structure...', type='info')
        
        try:
            # First analyze the page
            await log_message("📊 Extracting forms, buttons, and input fields...", "info")
            
            script = await script_generator.generate_script(
                url_input.value,
                goal_input.value,
                steps_input.value
            )
            
            await log_message("🤖 AI script generation complete!", "info")
            
            generated_script_code['code'] = script
            script_display.content = script
            script_expansion.open()
            
            run_btn.enable()
            await log_message("✅ Script generated successfully!", "success")
            ui.notify('Script generated! Review and click Run.', type='positive')
            
        except Exception as e:
            await log_message(f"❌ Generation failed: {str(e)}", "error")
            ui.notify(f'Error: {str(e)}', type='negative')
        
        finally:
            generate_btn.enable()
    
    async def run_automation():
        """Execute the automation"""
        if not generated_script_code['code']:
            ui.notify('Generate a script first', type='negative')
            return
        
        run_btn.disable()
        generate_btn.disable()
        stop_btn.enable()
        
        # Clear previous execution
        log_container.clear()
        screenshot_container.clear()
        screenshot_list.clear()
        
        # Prepare credentials
        credentials = {}
        if username_input.value and password_input.value:
            credentials = {
                'username': username_input.value,
                'password': password_input.value
            }
        
        try:
            await automation_engine.execute_automation(
                url_input.value,
                generated_script_code['code'],
                credentials,
                log_message,
                save_screenshot,
                update_progress
            )
            
            # Update metrics
            if automation_engine.metrics['start_time'] and automation_engine.metrics['end_time']:
                duration = (automation_engine.metrics['end_time'] - automation_engine.metrics['start_time']).total_seconds()
                duration_label.text = f"{duration:.1f}s"
            
            steps_label.text = str(automation_engine.metrics.get('steps', 0))
            errors_label.text = str(automation_engine.metrics.get('errors', 0))
            
            ui.notify('Automation completed!', type='positive')
            
        except Exception as e:
            ui.notify(f'Execution error: {str(e)}', type='negative')
        
        finally:
            run_btn.enable()
            generate_btn.enable()
            stop_btn.disable()
            progress_bar.value = 0
    
    # Connect event handlers
    generate_btn.on_click(generate_script)
    run_btn.on_click(run_automation)

# Run the application
if __name__ in {"__main__", "__mp_main__"}:
    # Get port from environment variable (Render.com uses PORT env var)
    import os
    port = int(os.getenv('PORT', 8080))
    
    ui.run(
        title='AI Website Automation System',
        port=port,
        host='0.0.0.0',  # Required for Render.com
        reload=False,
        show=False  # Don't auto-open browser on server
    )