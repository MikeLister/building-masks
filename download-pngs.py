import os
import requests
import mercantile
from tqdm import tqdm
from PIL import Image
from io import BytesIO
import numpy as np
from concurrent.futures import ThreadPoolExecutor

# === CONFIGURATION ===
BBOX = (-6.5, 49.9, 2.1, 55.9)  # (west, south, east, north)
ZOOM_LEVELS = range(0, 15)      # from z0 to z14 - excludes final
TILESERVER_URL = "http://localhost:8080/styles/building-mask/512"  # Adjust this if needed - note the /512 to get the tiles in 512x512 size
OUTPUT_DIR = "./tiles512"         # where PNGs will be saved
MAX_THREADS = 10

def replace_black_with_transparency(image):
    """Fast pixel manipulation using NumPy."""
    image = image.convert("RGBA")
    data = np.array(image)

    # Black pixels: all RGB = 0
    black_pixels = (data[:, :, 0] == 0) & (data[:, :, 1] == 0) & (data[:, :, 2] == 0)
    data[black_pixels] = [0, 0, 0, 0]  # Set alpha to 0

    return Image.fromarray(data, "RGBA")

def download_and_process_tile(tile):
    z, x, y = tile.z, tile.x, tile.y
    url = f"{TILESERVER_URL}/{z}/{x}/{y}.png"
    output_path = os.path.join(OUTPUT_DIR, str(z), str(x))
    os.makedirs(output_path, exist_ok=True)
    output_file = os.path.join(output_path, f"{y}.png")

    if os.path.exists(output_file):
        return

    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            image = Image.open(BytesIO(response.content))
            image = replace_black_with_transparency(image)
            image.save(output_file, "PNG")
        else:
            print(f"⚠️  Failed: {url} (HTTP {response.status_code})")
    except Exception as e:
        print(f"⚠️  Error processing {url}: {e}")

def main():
    for z in ZOOM_LEVELS:
        tiles = list(mercantile.tiles(*BBOX, zooms=[z]))
        print(f"Zoom {z}: {len(tiles)} tiles")
        with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
            list(tqdm(executor.map(download_and_process_tile, tiles), total=len(tiles), desc=f"Zoom {z}"))

if __name__ == "__main__":
    main()