import boto3
import os
from dotenv import load_dotenv
import tempfile
import json
from datetime import datetime

# Load environment variables
load_dotenv()

class MotiveDataDownloader:
    """Downloads and processes Motive website data from AWS S3"""
    
    def __init__(self):
        self.aws_access_key_id = os.getenv('AWS_ACCESS_KEY_ID')
        self.aws_secret_access_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        self.aws_region = os.getenv('AWS_REGION')
        self.bucket_name = os.getenv('AWS_BUCKET')
        
        # Create S3 client
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=self.aws_access_key_id,
            aws_secret_access_key=self.aws_secret_access_key,
            region_name=self.aws_region
        )
        
    def list_bucket_contents(self):
        """List all files in the S3 bucket"""
        try:
            response = self.s3_client.list_objects_v2(Bucket=self.bucket_name)
            
            if 'Contents' in response:
                print(f"📁 Contents of bucket '{self.bucket_name}':")
                for obj in response['Contents']:
                    print(f"   📄 {obj['Key']} (Size: {obj['Size']} bytes)")
                return [obj['Key'] for obj in response['Contents']]
            else:
                print(f"❌ No objects found in bucket '{self.bucket_name}'")
                return []
                
        except Exception as e:
            print(f"❌ Error listing bucket contents: {str(e)}")
            return []
    
    def download_web_content(self, save_path="../data/raw/"):
        """Download and save web content from S3"""
        key_name = 'web_content.txt'
        
        try:
            print(f"📥 Downloading {key_name} from S3...")
            
            # Create save directory if it doesn't exist
            os.makedirs(save_path, exist_ok=True)
            
            # Download file
            local_file_path = os.path.join(save_path, key_name)
            self.s3_client.download_file(self.bucket_name, key_name, local_file_path)
            
            print(f"✅ Successfully downloaded to: {local_file_path}")
            
            # Get file info
            file_size = os.path.getsize(local_file_path)
            print(f"📊 File size: {file_size:,} bytes")
            
            return local_file_path
            
        except Exception as e:
            print(f"❌ Error downloading web content: {str(e)}")
            return None
    
    def process_web_content(self, file_path):
        """Process the downloaded web content into structured format"""
        try:
            print(f"🔄 Processing web content from: {file_path}")
            
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse content into pages
            pages = self._parse_pages(content)
            
            print(f"📄 Processed {len(pages)} pages from Motive website")
            
            # Save processed data
            processed_file = file_path.replace('raw', 'processed').replace('.txt', '_processed.json')
            os.makedirs(os.path.dirname(processed_file), exist_ok=True)
            
            # Add metadata
            processed_data = {
                'metadata': {
                    'source': 'Motive Website',
                    'processed_at': datetime.now().isoformat(),
                    'total_pages': len(pages),
                    'data_source': 'AWS S3 - motiverse-2025-data'
                },
                'pages': pages
            }
            
            with open(processed_file, 'w', encoding='utf-8') as f:
                json.dump(processed_data, f, indent=2, ensure_ascii=False)
            
            print(f"💾 Saved processed data to: {processed_file}")
            
            # Print sample stats
            self._print_data_stats(pages)
            
            return processed_data
            
        except Exception as e:
            print(f"❌ Error processing web content: {str(e)}")
            return None
    
    def _parse_pages(self, content):
        """Parse content into individual pages"""
        pages = {}
        current_page = None
        current_data = []
        
        lines = content.split('\n')
        
        for line in lines:
            line = line.strip()
            
            if not line:
                continue
                
            # Check for page markers
            if line.startswith('PAGE:') or line.startswith('URL:'):
                # Save previous page
                if current_page:
                    pages[current_page] = {
                        'content': '\n'.join(current_data),
                        'word_count': len(' '.join(current_data).split()),
                        'tags': self._extract_fleet_tags(current_data)
                    }
                
                # Start new page
                current_page = line
                current_data = []
            else:
                current_data.append(line)
        
        # Add last page
        if current_page and current_data:
            pages[current_page] = {
                'content': '\n'.join(current_data),
                'word_count': len(' '.join(current_data).split()),
                'tags': self._extract_fleet_tags(current_data)
            }
        
        return pages
    
    def _extract_fleet_tags(self, data_lines):
        """Extract tags relevant to fleet management"""
        tags = []
        fleet_keywords = [
            'fleet', 'driver', 'vehicle', 'truck', 'safety', 'compliance',
            'eld', 'dashcam', 'gps', 'tracking', 'maintenance', 'fuel',
            'route', 'telematics', 'hours of service', 'DOT', 'FMCSA'
        ]
        
        content_text = ' '.join(data_lines).lower()
        
        for keyword in fleet_keywords:
            if keyword in content_text:
                tags.append(keyword)
        
        # Extract explicit tags
        for line in data_lines:
            if 'TAG:' in line or 'CATEGORY:' in line:
                tag = line.split(':', 1)[1].strip()
                if tag:
                    tags.append(tag)
        
        return list(set(tags))  # Remove duplicates
    
    def _print_data_stats(self, pages):
        """Print statistics about the processed data"""
        total_words = sum(page['word_count'] for page in pages.values())
        avg_words = total_words / len(pages) if pages else 0
        
        print(f"\n📊 Fleet Management Data Statistics:")
        print(f"   📄 Total Pages: {len(pages)}")
        print(f"   📝 Total Words: {total_words:,}")
        print(f"   📏 Average Words per Page: {avg_words:.0f}")
        
        # Show sample pages
        print(f"\n🔍 Sample Pages (first 3):")
        for i, (page_key, page_data) in enumerate(list(pages.items())[:3]):
            print(f"   {i+1}. {page_key[:60]}... ({page_data['word_count']} words)")
            if page_data['tags']:
                print(f"      🏷️  Tags: {', '.join(page_data['tags'][:5])}")

if __name__ == "__main__":
    print("🚚 Motive Fleet Management Chatbot - Data Downloader")
    print("=" * 50)
    
    downloader = MotiveDataDownloader()
    
    # List bucket contents first
    files = downloader.list_bucket_contents()
    
    if 'web_content.txt' in files:
        # Download web content
        file_path = downloader.download_web_content()
        
        if file_path:
            # Process the content
            processed_data = downloader.process_web_content(file_path)
            
            if processed_data:
                print(f"\n✅ Successfully downloaded and processed Motive website data!")
                print(f"   📁 Raw data: {file_path}")
                print(f"   📁 Processed data: data/processed/web_content_processed.json")
            else:
                print(f"❌ Failed to process the downloaded data")
        else:
            print(f"❌ Failed to download web content")
    else:
        print(f"❌ web_content.txt not found in bucket")
