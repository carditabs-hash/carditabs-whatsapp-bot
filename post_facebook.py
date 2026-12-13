import os
import requests
from datetime import datetime

PAGE_ID = os.environ["FB_PAGE_ID"]
ACCESS_TOKEN = os.environ["FB_PAGE_ACCESS_TOKEN"]
IG_USER_ID = os.environ.get("IG_USER_ID", "")

POSTS = [
    {
        "message": "CardiTabs - Lucknow ki trusted medical equipment store!\n\nECG Machines, BP Monitors, Pulse Oximeters, Stethoscopes, Hospital Furniture\n\nGhar baithe order karein, doorstep delivery!\nShop now: https://carditabs.com\n\n#CardiTabs #MedicalEquipment #Lucknow #HealthCare",
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/31pvP0c9SQL.jpg"
    },
    {
        "message": "Dil ka khayal rakhein - CardiTabs ke saath!\n\nHigh-quality ECG machines ab aapke ghar tak.\nAccurate readings, Fast results, ISO certified products\n\nOrder karein: https://carditabs.com\n\n#ECGMachine #HeartHealth #CardiTabs #Lucknow #MedicalDevices",
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/41-YB8zpOUL.jpg"
    },
    {
        "message": "Ghar pe professional health monitoring - CardiTabs!\n\nDigital BP Monitors, Pulse Oximeters, Digital Thermometers\n\nFast delivery all over India!\nhttps://carditabs.com\n\n#BPMonitor #PulseOximeter #HomeHealthcare #CardiTabs",
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/41k29ILvd3L-3.jpg"
    },
    {
        "message": "Hospital aur Clinic ke liye best equipment - CardiTabs!\n\nOT Tables, Hospital Beds, IV Stands, Surgical Instruments, Patient Monitors\n\nBulk orders pe special discount!\nhttps://carditabs.com\n\n#HospitalEquipment #ClinicSetup #MedicalSupplies #CardiTabs",
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/41AEhFPcw4L-1.jpg"
    },
    {
        "message": "CardiTabs - Quality aur Trust ka naam!\n\n10,000+ satisfied customers\nPan India delivery\n100% genuine products\n24/7 customer support\n\nhttps://carditabs.com\n\n#CardiTabs #TrustedBrand #MedicalEquipment #OnlineShopping",
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/410DfzgRCVL-3.jpg"
    },
    {
        "message": "Nurse aur Doctor ke liye perfect gift - CardiTabs!\n\nStethoscopes, Diagnostic Kits, BP Monitors, Pen Lights\n\nDoctor's Day ya Birthday pe best gift!\nhttps://carditabs.com\n\n#DoctorsGift #NurseLife #MedicalGifts #CardiTabs",
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/51AEd9kwNLL-3.jpg"
    },
    {
        "message": "Swasth rahein - CardiTabs ke saath!\n\nGhar pe hi karein health check-up:\nBlood Pressure check, Oxygen level monitor, Blood sugar testing, Temperature check\n\nhttps://carditabs.com\n\n#HomeHealthMonitoring #Wellness #CardiTabs #HealthyLife",
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/51JvAUQSTQL.jpg"
    },
]

def post_to_facebook(message):
    url = f"https://graph.facebook.com/v18.0/{PAGE_ID}/feed"
    payload = {
        "message": message,
        "access_token": ACCESS_TOKEN,
    }
    response = requests.post(url, data=payload)
    result = response.json()

    if "id" in result:
        print(f"Facebook post successful! Post ID: {result['id']}")
        return True
    else:
        print(f"Facebook Error: {result}")
        raise Exception(f"Facebook post failed: {result}")

def post_to_instagram(message, image_url):
    if not IG_USER_ID:
        print("IG_USER_ID not set - skipping Instagram")
        return False

    create_url = f"https://graph.facebook.com/v18.0/{IG_USER_ID}/media"
    create_payload = {
        "image_url": image_url,
        "caption": message,
        "access_token": ACCESS_TOKEN,
    }
    create_response = requests.post(create_url, data=create_payload)
    create_result = create_response.json()

    if "id" not in create_result:
        print(f"Instagram media create error: {create_result}")
        raise Exception(f"Instagram media create failed: {create_result}")

    container_id = create_result["id"]
    print(f"Instagram container created: {container_id}")

    publish_url = f"https://graph.facebook.com/v18.0/{IG_USER_ID}/media_publish"
    publish_payload = {
        "creation_id": container_id,
        "access_token": ACCESS_TOKEN,
    }
    publish_response = requests.post(publish_url, data=publish_payload)
    publish_result = publish_response.json()

    if "id" in publish_result:
        print(f"Instagram post successful! Post ID: {publish_result['id']}")
        return True
    else:
        print(f"Instagram publish error: {publish_result}")
        raise Exception(f"Instagram publish failed: {publish_result}")

if __name__ == "__main__":
    today = datetime.now().day
    post = POSTS[today % len(POSTS)]
    message = post["message"]
    image_url = post["image_url"]

    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Posting: {message[:60]}...")
    print(f"Image: {image_url}")

    post_to_facebook(message)
    post_to_instagram(message, image_url)
