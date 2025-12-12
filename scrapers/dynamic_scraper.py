"""
Dynamic Website Scraper using Selenium
"""
import os
import re
import json
import csv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from urllib.parse import urljoin, urlparse
from datetime import datetime
import time
import requests


class DynamicScraper:
    """Scraper for dynamic websites using Selenium"""
    
    def __init__(self, output_folder, progress_callback=None, log_callback=None):
        """
        Initialize the dynamic scraper
        
        Args:
            output_folder: Path to folder where images will be saved
            progress_callback: Function to call with progress updates (current, total)
            log_callback: Function to call with log messages
        """
        self.output_folder = output_folder
        self.progress_callback = progress_callback
        self.log_callback = log_callback
        
        # Create images folder if it doesn't exist
        self.images_folder = os.path.join(output_folder, 'images')
        os.makedirs(self.images_folder, exist_ok=True)
        
        # Create data folder for product information
        self.data_folder = os.path.join(output_folder, 'data')
        os.makedirs(self.data_folder, exist_ok=True)
        
        # Initialize Chrome driver
        self.driver = None
        self._setup_driver()
        
        # Session for downloading images
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        # Track downloaded image URLs to avoid duplicates
        self.downloaded_urls = set()
        self.downloaded_filenames = set()
    
    def _setup_driver(self):
        """Setup Chrome WebDriver with appropriate options"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # Run in background
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
        except Exception as e:
            self._log(f"Error initializing Chrome driver: {str(e)}")
            raise
    
    def _log(self, message):
        """Log a message using the callback"""
        if self.log_callback:
            self.log_callback(message)
    
    def _update_progress(self, current, total):
        """Update progress using the callback"""
        if self.progress_callback:
            self.progress_callback(current, total)
    
    def _is_valid_image_url(self, url):
        """Check if URL is a valid image URL"""
        if not url or url.strip() == '':
            return False
        
        # Skip data URIs and invalid URLs
        if url.startswith('data:') or url.startswith('javascript:'):
            return False
        
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.ico']
        parsed = urlparse(url)
        path = parsed.path.lower()
        
        # Check for image extensions
        if any(path.endswith(ext) for ext in image_extensions):
            return True
        
        # Check for image-related keywords in path
        image_keywords = ['image', 'img', 'photo', 'picture', 'product', 'media', 'asset']
        if any(keyword in path for keyword in image_keywords):
            return True
        
        # Check query parameters for image indicators
        if 'image' in parsed.query.lower() or 'img' in parsed.query.lower():
            return True
        
        # If URL doesn't have extension but looks like an image endpoint, accept it
        # Many APIs serve images without extensions
        if parsed.netloc and not path.endswith(('.html', '.htm', '.php', '.aspx', '.jsp')):
            return True
        
        return False
    
    def _sanitize_filename(self, filename):
        """Sanitize filename for filesystem safety while preserving original name"""
        # Remove or replace invalid characters for Windows/Linux filesystems
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Remove leading/trailing spaces and dots
        filename = filename.strip(' .')
        
        # Limit filename length (Windows has 255 char limit)
        if len(filename) > 200:
            name, ext = os.path.splitext(filename)
            filename = name[:200-len(ext)] + ext
        
        return filename if filename else 'image'
    
    def _download_image(self, img_url, page_num, img_index):
        """Download an image from URL using original filename"""
        try:
            # Clean URL - remove fragments
            clean_url = img_url.split('#')[0]
            
            # Check if this URL was already downloaded (duplicate check)
            if clean_url in self.downloaded_urls:
                self._log(f"Skipping duplicate image URL: {img_url}")
                return None
            
            response = self.session.get(clean_url, timeout=15, stream=True, allow_redirects=True)
            response.raise_for_status()
            
            # Check if response is actually an image
            content_type = response.headers.get('content-type', '').lower()
            if 'image' not in content_type and content_type:
                self._log(f"Warning: {img_url} may not be an image (Content-Type: {content_type})")
            
            # Extract original filename from URL
            parsed = urlparse(clean_url)
            original_filename = os.path.basename(parsed.path)
            
            # If no filename in URL, try to get from Content-Disposition header
            if not original_filename or original_filename == '':
                content_disposition = response.headers.get('Content-Disposition', '')
                if 'filename=' in content_disposition:
                    original_filename = content_disposition.split('filename=')[1].strip('"\'')
            
            # Determine file extension from original filename, URL, or Content-Type
            if original_filename and '.' in original_filename:
                ext = os.path.splitext(original_filename)[1]
            else:
                ext = os.path.splitext(parsed.path)[1]
            
            # If no extension, try to get from Content-Type
            if not ext or ext == '':
                if 'jpeg' in content_type or 'jpg' in content_type:
                    ext = '.jpg'
                elif 'png' in content_type:
                    ext = '.png'
                elif 'gif' in content_type:
                    ext = '.gif'
                elif 'webp' in content_type:
                    ext = '.webp'
                elif 'svg' in content_type:
                    ext = '.svg'
                else:
                    ext = '.jpg'  # Default
            
            # Use original filename if available, otherwise create one
            if original_filename and original_filename != '':
                # Remove extension from original filename and add correct one
                base_name = os.path.splitext(original_filename)[0]
                safe_filename = self._sanitize_filename(base_name) + ext
            else:
                # Fallback: use URL path segment or create generic name
                path_segments = [s for s in parsed.path.split('/') if s]
                if path_segments:
                    base_name = os.path.splitext(path_segments[-1])[0]
                    safe_filename = self._sanitize_filename(base_name) + ext
                else:
                    safe_filename = f"image_{page_num}_{img_index}{ext}"
            
            # Check if file with same name already exists (duplicate check)
            if safe_filename in self.downloaded_filenames:
                self._log(f"Skipping duplicate image filename: {safe_filename}")
                return None
            
            filepath = os.path.join(self.images_folder, safe_filename)
            
            # If file already exists on disk, skip it
            if os.path.exists(filepath):
                self._log(f"Skipping duplicate file (already exists): {safe_filename}")
                self.downloaded_urls.add(clean_url)
                self.downloaded_filenames.add(safe_filename)
                return filepath
            
            # Save image
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            # Verify file was saved and has content
            if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
                # Mark as downloaded
                self.downloaded_urls.add(clean_url)
                self.downloaded_filenames.add(safe_filename)
                return filepath
            else:
                self._log(f"Warning: Downloaded file is empty: {filepath}")
                return None
                
        except Exception as e:
            self._log(f"Error downloading image {img_url}: {str(e)}")
            return None
    
    def _extract_product_info(self, page_url):
        """Extract product title, info, and price from page"""
        product_data = {
            'title': '',
            'info': '',
            'price': ''
        }
        
        # Try to find product title - common selectors
        title_selectors = [
            'h1.product-title', 'h1.title', 'h1.product-name', 'h1.product',
            '.product-title', '.product-name', '.title', '[class*="product-title"]',
            '[class*="product-name"]', 'h1', 'h2.product-title'
        ]
        
        for selector in title_selectors:
            try:
                title_elem = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if title_elem:
                    product_data['title'] = title_elem[0].text.strip()
                    if product_data['title']:
                        break
            except:
                continue
        
        # Try to find product price - common selectors
        price_selectors = [
            '.price', '.product-price', '.cost', '.amount', '[class*="price"]',
            '[class*="cost"]', '[data-price]', '[itemprop="price"]',
            '.current-price', '.sale-price', '.regular-price'
        ]
        
        for selector in price_selectors:
            try:
                price_elem = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if price_elem:
                    price_text = price_elem[0].text.strip()
                    # Extract price (numbers, currency symbols, commas)
                    price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
                    if price_match:
                        product_data['price'] = price_text
                        break
            except:
                continue
        
        # Try to find product info/description - common selectors
        info_selectors = [
            '.product-description', '.product-info', '.description', '.details',
            '[class*="description"]', '[class*="product-info"]', '[class*="details"]',
            '.product-details', '.product-summary', '[itemprop="description"]'
        ]
        
        for selector in info_selectors:
            try:
                info_elem = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if info_elem:
                    product_data['info'] = info_elem[0].text.strip()
                    if product_data['info']:
                        # Limit description length
                        if len(product_data['info']) > 500:
                            product_data['info'] = product_data['info'][:500] + '...'
                        break
            except:
                continue
        
        return product_data
    
    def scrape_page(self, url, page_num):
        """
        Scrape a single page
        
        Args:
            url: URL to scrape (with {} replaced by page number)
            page_num: Page number to replace in URL
            
        Returns:
            Dictionary with images and product data
        """
        # Replace {} with page number
        page_url = url.replace('{}', str(page_num))
        
        try:
            self._log(f"Scraping page {page_num}: {page_url}")
            self.driver.get(page_url)
            
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Scroll to load lazy-loaded images
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)  # Wait for lazy loading
            
            # Extract product information
            product_data = self._extract_product_info(page_url)
            
            if product_data['title']:
                self._log(f"Product Title: {product_data['title']}")
            if product_data['price']:
                self._log(f"Product Price: {product_data['price']}")
            if product_data['info']:
                self._log(f"Product Info: {product_data['info']}")
            
            images_data = []
            
            # Find all img tags
            img_tags = self.driver.find_elements(By.TAG_NAME, "img")
            
            self._log(f"Found {len(img_tags)} img tags on page {page_num}")
            
            for idx, img in enumerate(img_tags):
                try:
                    # Check multiple possible attributes for image URLs
                    img_url = (img.get_attribute('src') or 
                              img.get_attribute('data-src') or 
                              img.get_attribute('data-lazy-src') or
                              img.get_attribute('data-original') or
                              img.get_attribute('data-image') or
                              img.get_attribute('data-url') or
                              img.get_attribute('srcset'))
                    
                    alt_text = img.get_attribute('alt') or 'No alt text'
                    title_text = img.get_attribute('title') or ''
                    
                    # Handle srcset (contains multiple URLs)
                    if img_url and 'srcset' in str(img.get_attribute('srcset') or ''):
                        srcset = img.get_attribute('srcset') or ''
                        # Extract first URL from srcset
                        if srcset:
                            img_url = srcset.split(',')[0].strip().split()[0]
                    
                    if img_url:
                        # Clean up URL (remove query params from srcset if present)
                        img_url = img_url.split('?')[0] if '?' in img_url else img_url
                        
                        # Convert relative URLs to absolute
                        img_url = urljoin(page_url, img_url)
                        
                        # Skip invalid URLs
                        if not img_url or img_url.startswith('data:') or img_url.startswith('javascript:'):
                            continue
                        
                        # Check if it's a valid image URL (more lenient now)
                        if self._is_valid_image_url(img_url):
                            images_data.append((img_url, alt_text or title_text))
                            
                            # Download image
                            downloaded_path = self._download_image(img_url, page_num, idx)
                            if downloaded_path:
                                self._log(f"Downloaded: {img_url} (Alt: {alt_text or title_text})")
                            else:
                                self._log(f"Failed to download: {img_url}")
                        else:
                            self._log(f"Skipped invalid image URL: {img_url}")
                except Exception as e:
                    self._log(f"Error processing image {idx}: {str(e)}")
                    continue
            
            self._log(f"Total valid images found on page {page_num}: {len(images_data)}")
            
            return {
                'images': images_data,
                'product': product_data
            }
            
        except TimeoutException:
            self._log(f"Timeout loading page {page_num}")
            return []
        except WebDriverException as e:
            self._log(f"WebDriver error on page {page_num}: {str(e)}")
            return []
        except Exception as e:
            self._log(f"Unexpected error on page {page_num}: {str(e)}")
            return []
    
    def _save_product_data(self, products, images):
        """Save product information to CSV and JSON files"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Save to JSON
            json_file = os.path.join(self.data_folder, f"products_{timestamp}.json")
            data_to_save = {
                'scrape_date': datetime.now().isoformat(),
                'total_products': len(products),
                'total_images': len(images),
                'products': []
            }
            
            # Combine product data with their images
            for idx, product in enumerate(products):
                product_entry = {
                    'product_number': idx + 1,
                    'title': product.get('title', ''),
                    'price': product.get('price', ''),
                    'info': product.get('info', ''),
                    'images': []
                }
                
                # Find images for this product (if we can match them)
                # For now, we'll include all images
                for img_url, alt_text in images:
                    product_entry['images'].append({
                        'url': img_url,
                        'alt_text': alt_text
                    })
                
                data_to_save['products'].append(product_entry)
            
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, indent=2, ensure_ascii=False)
            
            self._log(f"Product data saved to JSON: {json_file}")
            
            # Save to CSV
            csv_file = os.path.join(self.data_folder, f"products_{timestamp}.csv")
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Product Number', 'Title', 'Price', 'Info', 'Image URLs', 'Image Alt Texts'])
                
                for idx, product in enumerate(products):
                    # Get all image URLs and alt texts
                    img_urls = [img[0] for img in images]
                    img_alts = [img[1] for img in images]
                    
                    writer.writerow([
                        idx + 1,
                        product.get('title', ''),
                        product.get('price', ''),
                        product.get('info', ''),
                        ' | '.join(img_urls),
                        ' | '.join(img_alts)
                    ])
            
            self._log(f"Product data saved to CSV: {csv_file}")
            
            # Also save a simple text file
            txt_file = os.path.join(self.data_folder, f"products_{timestamp}.txt")
            with open(txt_file, 'w', encoding='utf-8') as f:
                f.write("="*60 + "\n")
                f.write("PRODUCT INFORMATION\n")
                f.write("="*60 + "\n")
                f.write(f"Scrape Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Total Products: {len(products)}\n")
                f.write(f"Total Images: {len(images)}\n")
                f.write("="*60 + "\n\n")
                
                for idx, product in enumerate(products, 1):
                    f.write(f"Product {idx}:\n")
                    f.write(f"  Title: {product.get('title', 'N/A')}\n")
                    f.write(f"  Price: {product.get('price', 'N/A')}\n")
                    f.write(f"  Info: {product.get('info', 'N/A')}\n")
                    f.write(f"  Images: {len(images)} found\n")
                    f.write("-"*60 + "\n\n")
            
            self._log(f"Product data saved to TXT: {txt_file}")
            
        except Exception as e:
            self._log(f"Error saving product data: {str(e)}")
    
    def scrape(self, url_template, num_pages):
        """
        Scrape multiple pages
        
        Args:
            url_template: URL template with {} for page number
            num_pages: Number of pages to scrape
            
        Returns:
            Dictionary with scraping results
        """
        all_images = []
        all_products = []
        
        try:
            for page_num in range(1, num_pages + 1):
                self._update_progress(page_num, num_pages)
                page_data = self.scrape_page(url_template, page_num)
                all_images.extend(page_data['images'])
                if page_data['product']['title'] or page_data['product']['price']:
                    all_products.append(page_data['product'])
                time.sleep(1)  # Be polite to the server
            
            self._log(f"\nScraping completed! Total images found: {len(all_images)}")
            self._log(f"Total products found: {len(all_products)}")
            
            # Save product data to files
            if all_products or all_images:
                self._save_product_data(all_products, all_images)
        finally:
            self.cleanup()
        
        return {
            'total_images': len(all_images),
            'images': all_images,
            'products': all_products,
            'output_folder': self.images_folder,
            'data_folder': self.data_folder
        }
    
    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

