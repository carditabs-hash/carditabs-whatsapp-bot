import os
import time
import requests
from datetime import datetime

PAGE_ID = os.environ["FB_PAGE_ID"]
ACCESS_TOKEN = os.environ["FB_PAGE_ACCESS_TOKEN"]
IG_USER_ID = os.environ.get("IG_USER_ID", "")

# 7 posts - har din ek alag post (week ke hisaab se rotate)
POSTS = [
    {
        "message": (
            "CardiTabs - Lucknow ki #1 Medical Equipment Store!\n\n"
            "ECG Machines | BP Monitors | Pulse Oximeters\n"
            "Stethoscopes | Hospital Beds | OT Tables\n\n"
            "Pan India Doorstep Delivery\n"
            "100% Genuine Products | ISO Certified\n"
            "Support: +91 95591 02009\n\n"
            "Order Now: https://carditabs.com\n\n"
            "#CardiTabs #MedicalEquipment #Lucknow #HealthCare #MedicalStore"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/31pvP0c9SQL.jpg"
    },
    {
        "message": (
            "Apne dil ka khayal rakhein!\n\n"
            "CardiTabs ECG Machines:\n"
            "Accurate 12-Lead ECG\n"
            "Fast Results in 30 seconds\n"
            "ISO & CE Certified\n"
            "Clinic & Home use dono ke liye\n\n"
            "Lucknow se pan India delivery!\n"
            "Shop: https://carditabs.com\n\n"
            "#ECGMachine #HeartHealth #CardiTabs #Cardiology #MedicalDevices"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/41-YB8zpOUL.jpg"
    },
    {
        "message": (
            "Ghar pe hi karein apna health check-up!\n\n"
            "CardiTabs Home Monitoring Range:\n"
            "Digital BP Monitor - Rs.999 se shuru\n"
            "Pulse Oximeter - Rs.499 se shuru\n"
            "Digital Thermometer - Rs.299 se shuru\n"
            "Glucometer - Rs.799 se shuru\n\n"
            "Free shipping on orders above Rs.999!\n"
            "https://carditabs.com\n\n"
            "#BPMonitor #PulseOximeter #HomeHealthcare #CardiTabs #Wellness"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/41k29ILvd3L-3.jpg"
    },
    {
        "message": (
            "Hospital & Clinic setup karein CardiTabs ke saath!\n\n"
            "Complete Hospital Equipment:\n"
            "Hospital Beds (Manual & Electric)\n"
            "OT Tables & Surgical Lights\n"
            "IV Stands & Infusion Pumps\n"
            "Patient Monitors\n"
            "Surgical Instruments\n\n"
            "Bulk Orders pe Special Discount!\n"
            "Call: +91 95591 02009\n"
            "https://carditabs.com\n\n"
            "#HospitalEquipment #ClinicSetup #MedicalSupplies #CardiTabs #Lucknow"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/41AEhFPcw4L-1.jpg"
    },
    {
        "message": (
            "10,000+ Customers ka Bharosa - CardiTabs!\n\n"
            "Kyun choose karein CardiTabs?\n\n"
            "100% Genuine & Certified Products\n"
            "Best Price Guarantee\n"
            "Pan India Fast Delivery\n"
            "1 Year Warranty on most products\n"
            "Expert Customer Support\n"
            "Easy Returns & Exchange\n\n"
            "Lucknow ka sabse trusted medical store!\n"
            "https://carditabs.com\n\n"
            "#CardiTabs #TrustedBrand #MedicalEquipment #BestPrice #Lucknow"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/410DfzgRCVL-3.jpg"
    },
    {
        "message": (
            "Doctor & Nurse ke liye perfect gift!\n\n"
            "CardiTabs Gift Ideas:\n"
            "Stethoscopes\n"
            "Diagnostic Kits\n"
            "BP Monitors\n"
            "Diagnostic Pen Lights\n"
            "Pulse Oximeters\n\n"
            "Doctor's Day, Birthday ya Graduation -\n"
            "best gift jo useful bhi ho!\n\n"
            "Gift khareedein: https://carditabs.com\n\n"
            "#DoctorsDay #NurseGift #MedicalGifts #CardiTabs #DoctorLife"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/51AEd9kwNLL-3.jpg"
    },
    {
        "message": (
            "Swasth parivar, khush parivar!\n\n"
            "Ghar pe complete health station banayein:\n"
            "BP Monitor - roz check karein\n"
            "SpO2 Oximeter - oxygen level monitor\n"
            "Glucometer - sugar control karein\n"
            "Thermometer - fever track karein\n"
            "Weighing Scale - weight manage karein\n\n"
            "Ek baar invest karein, saalon tak faida!\n"
            "https://carditabs.com\n\n"
            "#HomeHealthMonitoring #FamilyHealth #CardiTabs #HealthyLifestyle #Lucknow"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/51JvAUQSTQL.jpg"
    },
]


def post_to_facebook(message, image_url):
    # Photo post (image + caption)
    url = f"https://graph.facebook.com/v18.0/{PAGE_ID}/photos"
    payload = {
        "url": image_url,
        "caption": message,
        "access_token": ACCESS_TOKEN,
    }
    response = requests.post(url, data=payload)
    result = response.json()

    if "id" in result:
        print(f"Facebook photo post successful! Post ID: {result['id']}")
        return True
    else:
        # Fallback: text-only post
        print(f"Photo post failed ({result}), trying text-only...")
        url2 = f"https://graph.facebook.com/v18.0/{PAGE_ID}/feed"
        payload2 = {"message": message, "access_token": ACCESS_TOKEN}
        r2 = requests.post(url2, data=payload2)
        r2_json = r2.json()
        if "id" in r2_json:
            print(f"Facebook text post successful! Post ID: {r2_json['id']}")
            return True
        raise Exception(f"Facebook post failed: {r2_json}")


def post_to_instagram(message, image_url):
    if not IG_USER_ID:
        print("IG_USER_ID not set - skipping Instagram")
        return False

    # Step 1: Create media container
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

    # Instagram ko image process karne ka time dena padta hai
    print("Waiting 10 seconds for Instagram to process image...")
    time.sleep(10)

    # Step 2: Publish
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
    # Day of week (0=Mon ... 6=Sun) se rotate - har hafte same day same post
    today = datetime.now().weekday()
    post = POSTS[today % len(POSTS)]
    message = post["message"]
    image_url = post["image_url"]

    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Day: {today} -> Post index: {today % len(POSTS)}")
    print(f"Posting: {message[:60]}...")
    print(f"Image: {image_url}")

    post_to_facebook(message, image_url)
    post_to_instagram(message, image_url)
import os
import requests
from datetime import datetime

PAGE_ID = os.environ["FB_PAGE_ID"]
ACCESS_TOKEN = os.environ["FB_PAGE_ACCESS_TOKEN"]
IG_USER_ID = os.environ.get("IG_USER_ID", "")

# 7 posts - har din ek alag post (week ke hisaab se rotate)
POSTS = [
    {
        "message": (
            "CardiTabs - Lucknow ki #1 Medical Equipment Store!\n\n"
            "ECG Machines | BP Monitors | Pulse Oximeters\n"
            "Stethoscopes | Hospital Beds | OT Tables\n\n"
            "Pan India Doorstep Delivery\n"
            "100% Genuine Products | ISO Certified\n"
            "Support: +91 95591 02009\n\n"
            "Order Now: https://carditabs.com\n\n"
            "#CardiTabs #MedicalEquipment #Lucknow #HealthCare #MedicalStore"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/31pvP0c9SQL.jpg"
    },
    {
        "message": (
            "Apne dil ka khayal rakhein!\n\n"
            "CardiTabs ECG Machines:\n"
            "Accurate 12-Lead ECG\n"
            "Fast Results in 30 seconds\n"
            "ISO & CE Certified\n"
            "Clinic & Home use dono ke liye\n\n"
            "Lucknow se pan India delivery!\n"
            "Shop: https://carditabs.com\n\n"
            "#ECGMachine #HeartHealth #CardiTabs #Cardiology #MedicalDevices"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/41-YB8zpOUL.jpg"
    },
    {
        "message": (
            "Ghar pe hi karein apna health check-up!\n\n"
            "CardiTabs Home Monitoring Range:\n"
            "Digital BP Monitor - Rs.999 se shuru\n"
            "Pulse Oximeter - Rs.499 se shuru\n"
            "Digital Thermometer - Rs.299 se shuru\n"
            "Glucometer - Rs.799 se shuru\n\n"
            "Free shipping on orders above Rs.999!\n"
            "https://carditabs.com\n\n"
            "#BPMonitor #PulseOximeter #HomeHealthcare #CardiTabs #Wellness"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/41k29ILvd3L-3.jpg"
    },
    {
        "message": (
            "Hospital & Clinic setup karein CardiTabs ke saath!\n\n"
            "Complete Hospital Equipment:\n"
            "Hospital Beds (Manual & Electric)\n"
            "OT Tables & Surgical Lights\n"
            "IV Stands & Infusion Pumps\n"
            "Patient Monitors\n"
            "Surgical Instruments\n\n"
            "Bulk Orders pe Special Discount!\n"
            "Call: +91 95591 02009\n"
            "https://carditabs.com\n\n"
            "#HospitalEquipment #ClinicSetup #MedicalSupplies #CardiTabs #Lucknow"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/41AEhFPcw4L-1.jpg"
    },
    {
        "message": (
            "10,000+ Customers ka Bharosa - CardiTabs!\n\n"
            "Kyun choose karein CardiTabs?\n\n"
            "100% Genuine & Certified Products\n"
            "Best Price Guarantee\n"
            "Pan India Fast Delivery\n"
            "1 Year Warranty on most products\n"
            "Expert Customer Support\n"
            "Easy Returns & Exchange\n\n"
            "Lucknow ka sabse trusted medical store!\n"
            "https://carditabs.com\n\n"
            "#CardiTabs #TrustedBrand #MedicalEquipment #BestPrice #Lucknow"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/410DfzgRCVL-3.jpg"
    },
    {
        "message": (
            "Doctor & Nurse ke liye perfect gift!\n\n"
            "CardiTabs Gift Ideas:\n"
            "Stethoscopes\n"
            "Diagnostic Kits\n"
            "BP Monitors\n"
            "Diagnostic Pen Lights\n"
            "Pulse Oximeters\n\n"
            "Doctor's Day, Birthday ya Graduation -\n"
            "best gift jo useful bhi ho!\n\n"
            "Gift khareedein: https://carditabs.com\n\n"
            "#DoctorsDay #NurseGift #MedicalGifts #CardiTabs #DoctorLife"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/51AEd9kwNLL-3.jpg"
    },
    {
        "message": (
            "Swasth parivar, khush parivar!\n\n"
            "Ghar pe complete health station banayein:\n"
            "BP Monitor - roz check karein\n"
            "SpO2 Oximeter - oxygen level monitor\n"
            "Glucometer - sugar control karein\n"
            "Thermometer - fever track karein\n"
            "Weighing Scale - weight manage karein\n\n"
            "Ek baar invest karein, saalon tak faida!\n"
            "https://carditabs.com\n\n"
            "#HomeHealthMonitoring #FamilyHealth #CardiTabs #HealthyLifestyle #Lucknow"
        ),
        "image_url": "https://carditabs.com/wp-content/uploads/2026/11/51JvAUQSTQL.jpg"
    },
]


def post_to_facebook(message, image_url):
    # Photo post (image + caption) - text-only se zyada engaging
    url = f"https://graph.facebook.com/v18.0/{PAGE_ID}/photos"
    payload = {
        "url": image_url,
        "caption": message,
        "access_token": ACCESS_TOKEN,
    }
    response = requests.post(url, data=payload)
    result = response.json()

    if "id" in result:
        print(f"Facebook photo post successful! Post ID: {result['id']}")
        return True
    else:
        # Fallback: text-only post
        print(f"Photo post failed ({result}), trying text-only...")
        url2 = f"https://graph.facebook.com/v18.0/{PAGE_ID}/feed"
        payload2 = {"message": message, "access_token": ACCESS_TOKEN}
        r2 = requests.post(url2, data=payload2)
        r2_json = r2.json()
        if "id" in r2_json:
            print(f"Facebook text post successful! Post ID: {r2_json['id']}")
            return True
        raise Exception(f"Facebook post failed: {r2_json}")


def post_to_instagram(message, image_url):
    if not IG_USER_ID:
        print("IG_USER_ID not set - skipping Instagram")
        return False

    # Step 1: Create media container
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

    # Step 2: Publish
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
    # Day of week (0=Mon ... 6=Sun) se rotate - har hafte same day same post
    today = datetime.now().weekday()
    post = POSTS[today % len(POSTS)]
    message = post["message"]
    image_url = post["image_url"]

    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Day: {today} -> Post index: {today % len(POSTS)}")
    print(f"Posting: {message[:60]}...")
    print(f"Image: {image_url}")

    post_to_facebook(message, image_url)
    post_to_instagram(message, image_url)
