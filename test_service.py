"""
Test script for background removal service
This script helps you quickly test the service with sample images
"""

import requests
import sys
from pathlib import Path


def test_remove_background(image_path: str, output_path: str = "output_no_bg.png"):
    """Test removing background only"""
    print(f"🔄 Testing background removal for: {image_path}")
    
    url = "http://localhost:8000/remove-background"
    
    with open(image_path, 'rb') as f:
        files = {'file': ('image.jpg', f, 'image/jpeg')}
        data = {'output_format': 'png'}
        
        try:
            response = requests.post(url, files=files, data=data)
            response.raise_for_status()
            
            with open(output_path, 'wb') as out:
                out.write(response.content)
            
            print(f"✅ Success! Saved to: {output_path}")
            return True
        except requests.exceptions.ConnectionError:
            print("❌ Error: Cannot connect to server. Is it running?")
            print("   Run: python app.py")
            return False
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return False


def test_with_white_background(image_path: str, output_path: str = "output_white_bg.png"):
    """Test removing background and applying white background"""
    print(f"\n🔄 Testing with white background for: {image_path}")
    
    url = "http://localhost:8000/remove-and-replace"
    
    with open(image_path, 'rb') as f:
        files = {'file': ('image.jpg', f, 'image/jpeg')}
        data = {
            'background_color': '#FFFFFF',
            'output_format': 'png'
        }
        
        try:
            response = requests.post(url, files=files, data=data)
            response.raise_for_status()
            
            with open(output_path, 'wb') as out:
                out.write(response.content)
            
            print(f"✅ Success! Saved to: {output_path}")
            return True
        except requests.exceptions.ConnectionError:
            print("❌ Error: Cannot connect to server. Is it running?")
            return False
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return False


def test_with_custom_color(image_path: str, color: str = "#FF0000", output_path: str = "output_custom_bg.png"):
    """Test removing background and applying custom color"""
    print(f"\n🔄 Testing with custom color ({color}) for: {image_path}")
    
    url = "http://localhost:8000/remove-and-replace"
    
    with open(image_path, 'rb') as f:
        files = {'file': ('image.jpg', f, 'image/jpeg')}
        data = {
            'background_color': color,
            'output_format': 'png'
        }
        
        try:
            response = requests.post(url, files=files, data=data)
            response.raise_for_status()
            
            with open(output_path, 'wb') as out:
                out.write(response.content)
            
            print(f"✅ Success! Saved to: {output_path}")
            return True
        except requests.exceptions.ConnectionError:
            print("❌ Error: Cannot connect to server. Is it running?")
            return False
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return False


def test_with_image_background(image_path: str, bg_image_path: str, output_path: str = "output_image_bg.png"):
    """Test removing background and applying image background"""
    print(f"\n🔄 Testing with image background for: {image_path}")
    
    url = "http://localhost:8000/remove-and-replace"
    
    with open(image_path, 'rb') as f, open(bg_image_path, 'rb') as bg:
        files = {
            'file': ('image.jpg', f, 'image/jpeg'),
            'background_image': ('background.jpg', bg, 'image/jpeg')
        }
        data = {'output_format': 'png'}
        
        try:
            response = requests.post(url, files=files, data=data)
            response.raise_for_status()
            
            with open(output_path, 'wb') as out:
                out.write(response.content)
            
            print(f"✅ Success! Saved to: {output_path}")
            return True
        except requests.exceptions.ConnectionError:
            print("❌ Error: Cannot connect to server. Is it running?")
            return False
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return False


def check_server():
    """Check if server is running"""
    try:
        response = requests.get("http://localhost:8000/")
        return response.status_code == 200
    except:
        return False


def main():
    print("=" * 60)
    print("Background Removal Service - Test Script")
    print("=" * 60)
    
    # Check if server is running
    if not check_server():
        print("\n⚠️  Server is not running!")
        print("Please start the server first:")
        print("   python app.py")
        print("\nOr use batch processing instead:")
        print("   python batch_process.py --input-dir ./images --output-dir ./output")
        return
    
    print("\n✅ Server is running!")
    
    # Get image path
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        print("\n📸 Please provide an image path:")
        print("   python test_service.py path/to/your/image.jpg")
        print("\nOr download a test image:")
        print("   curl -o test_image.jpg https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=400")
        return
    
    # Check if image exists
    if not Path(image_path).exists():
        print(f"\n❌ Error: Image not found: {image_path}")
        return
    
    print(f"\n📸 Testing with image: {image_path}\n")
    
    # Run tests
    test_remove_background(image_path)
    test_with_white_background(image_path)
    test_with_custom_color(image_path, "#00FF00", "output_green_bg.png")
    
    print("\n" + "=" * 60)
    print("✅ Testing complete! Check the output files:")
    print("   - output_no_bg.png (transparent background)")
    print("   - output_white_bg.png (white background)")
    print("   - output_green_bg.png (green background)")
    print("=" * 60)


if __name__ == "__main__":
    main()
