"""
WebScraperUI - GUI Module using Tkinter
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import os
from scrapers.normal_scraper import NormalScraper
from scrapers.dynamic_scraper import DynamicScraper


class WebScraperGUI:
    """Main GUI class for WebScraperUI"""
    
    def __init__(self):
        """Initialize the GUI"""
        self.root = tk.Tk()
        self.root.title("WebScraperUI")
        self.root.geometry("800x700")
        self.root.resizable(True, True)
        
        # Variables
        self.url_var = tk.StringVar(value="https://example.com/page/{}")
        self.pages_var = tk.StringVar(value="1")
        self.scraper_type_var = tk.StringVar(value="normal")
        self.output_folder_var = tk.StringVar(value=os.path.join(os.getcwd(), "output"))
        
        # Scraping state
        self.is_scraping = False
        self.scraper_thread = None
        
        # Setup UI
        self._create_widgets()
        
        # Center window
        self._center_window()
    
    def _center_window(self):
        """Center the window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def _create_widgets(self):
        """Create all GUI widgets"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(6, weight=1)
        
        # URL Input
        ttk.Label(main_frame, text="URL Template (use {} for page number):").grid(
            row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 5)
        )
        url_entry = ttk.Entry(main_frame, textvariable=self.url_var, width=60)
        url_entry.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Number of Pages
        ttk.Label(main_frame, text="Number of Pages:").grid(
            row=2, column=0, sticky=tk.W, pady=(0, 5)
        )
        pages_entry = ttk.Entry(main_frame, textvariable=self.pages_var, width=20)
        pages_entry.grid(row=2, column=1, sticky=tk.W, pady=(0, 10))
        
        # Output Folder Selection
        ttk.Label(main_frame, text="Output Folder:").grid(
            row=3, column=0, sticky=tk.W, pady=(0, 5)
        )
        folder_frame = ttk.Frame(main_frame)
        folder_frame.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=(0, 10))
        folder_frame.columnconfigure(0, weight=1)
        
        folder_entry = ttk.Entry(folder_frame, textvariable=self.output_folder_var, width=50)
        folder_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        folder_btn = ttk.Button(folder_frame, text="Browse", command=self._select_output_folder)
        folder_btn.grid(row=0, column=1)
        
        # Scraper Type Radio Buttons
        scraper_frame = ttk.LabelFrame(main_frame, text="Scraper Type", padding="10")
        scraper_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        normal_radio = ttk.Radiobutton(
            scraper_frame,
            text="Normal Website Scraper (Requests + BeautifulSoup)",
            variable=self.scraper_type_var,
            value="normal"
        )
        normal_radio.grid(row=0, column=0, sticky=tk.W, pady=5)
        
        dynamic_radio = ttk.Radiobutton(
            scraper_frame,
            text="Dynamic Website Scraper (Selenium)",
            variable=self.scraper_type_var,
            value="dynamic"
        )
        dynamic_radio.grid(row=1, column=0, sticky=tk.W, pady=5)
        
        # Start Button
        self.start_btn = ttk.Button(
            main_frame,
            text="Start Scraping",
            command=self._start_scraping,
            width=20
        )
        self.start_btn.grid(row=5, column=0, columnspan=2, pady=10)
        
        # Progress Bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            main_frame,
            variable=self.progress_var,
            maximum=100,
            length=400,
            mode='determinate'
        )
        self.progress_bar.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Progress Label
        self.progress_label = ttk.Label(main_frame, text="Ready")
        self.progress_label.grid(row=7, column=0, columnspan=2, pady=(0, 5))
        
        # Log Section
        log_frame = ttk.LabelFrame(main_frame, text="Log", padding="5")
        log_frame.grid(row=8, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # Scrollbar for log
        log_scrollbar = ttk.Scrollbar(log_frame)
        log_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Log Text Widget
        self.log_text = tk.Text(
            log_frame,
            height=15,
            width=70,
            wrap=tk.WORD,
            yscrollcommand=log_scrollbar.set
        )
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_scrollbar.config(command=self.log_text.yview)
        
        # Make log read-only
        self.log_text.config(state=tk.DISABLED)
    
    def _select_output_folder(self):
        """Open folder dialog to select output folder"""
        folder = filedialog.askdirectory(initialdir=self.output_folder_var.get())
        if folder:
            self.output_folder_var.set(folder)
    
    def _log(self, message):
        """Add a message to the log"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.root.update_idletasks()
    
    def _update_progress(self, current, total):
        """Update progress bar"""
        if total > 0:
            progress = (current / total) * 100
            self.progress_var.set(progress)
            self.progress_label.config(text=f"Progress: {current}/{total} pages")
        self.root.update_idletasks()
    
    def _validate_inputs(self):
        """Validate user inputs"""
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter a URL template")
            return False
        
        if '{}' not in url:
            messagebox.showwarning(
                "Warning",
                "URL template should contain {} for page number replacement"
            )
        
        try:
            num_pages = int(self.pages_var.get().strip())
            if num_pages < 1:
                raise ValueError("Number of pages must be at least 1")
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number of pages")
            return False
        
        output_folder = self.output_folder_var.get().strip()
        if not output_folder:
            messagebox.showerror("Error", "Please select an output folder")
            return False
        
        return True
    
    def _start_scraping(self):
        """Start the scraping process in a separate thread"""
        if self.is_scraping:
            messagebox.showwarning("Warning", "Scraping is already in progress")
            return
        
        if not self._validate_inputs():
            return
        
        # Disable start button
        self.start_btn.config(state=tk.DISABLED)
        self.is_scraping = True
        
        # Clear log
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        # Reset progress
        self.progress_var.set(0)
        self.progress_label.config(text="Starting...")
        
        # Start scraping in separate thread
        self.scraper_thread = threading.Thread(target=self._scrape_thread, daemon=True)
        self.scraper_thread.start()
    
    def _scrape_thread(self):
        """Scraping thread function"""
        try:
            url_template = self.url_var.get().strip()
            num_pages = int(self.pages_var.get().strip())
            output_folder = self.output_folder_var.get().strip()
            scraper_type = self.scraper_type_var.get()
            
            # Create output folder if it doesn't exist
            os.makedirs(output_folder, exist_ok=True)
            
            # Initialize scraper
            if scraper_type == "normal":
                self._log("Initializing Normal Scraper (Requests + BeautifulSoup)...")
                scraper = NormalScraper(
                    output_folder,
                    progress_callback=self._update_progress,
                    log_callback=self._log
                )
            else:
                self._log("Initializing Dynamic Scraper (Selenium)...")
                scraper = DynamicScraper(
                    output_folder,
                    progress_callback=self._update_progress,
                    log_callback=self._log
                )
            
            # Start scraping
            self._log(f"Starting to scrape {num_pages} page(s)...")
            self._log(f"URL Template: {url_template}\n")
            
            results = scraper.scrape(url_template, num_pages)
            
            # Log product information
            if results.get('products'):
                self._log("\n" + "="*50)
                self._log("PRODUCT INFORMATION:")
                self._log("="*50)
                for idx, product in enumerate(results['products'], 1):
                    self._log(f"\nProduct {idx}:")
                    if product.get('title'):
                        self._log(f"  Title: {product['title']}")
                    if product.get('price'):
                        self._log(f"  Price: {product['price']}")
                    if product.get('info'):
                        self._log(f"  Info: {product['info']}")
                self._log("="*50 + "\n")
            
            # Show success message
            self.root.after(0, self._show_success, results)
            
        except Exception as e:
            error_msg = f"Error during scraping: {str(e)}"
            self._log(error_msg)
            self.root.after(0, lambda: messagebox.showerror("Error", error_msg))
        finally:
            # Re-enable start button
            self.is_scraping = False
            self.root.after(0, lambda: self.start_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.progress_label.config(text="Completed"))
    
    def _show_success(self, results):
        """Show success popup with results"""
        products_count = len(results.get('products', []))
        data_folder = results.get('data_folder', 'N/A')
        message = (
            f"Scraping completed successfully!\n\n"
            f"Total images found: {results['total_images']}\n"
            f"Total products found: {products_count}\n"
            f"Images saved to: {results['output_folder']}\n"
            f"Product data saved to: {data_folder}"
        )
        messagebox.showinfo("Success", message)
    
    def run(self):
        """Start the GUI main loop"""
        self.root.mainloop()

