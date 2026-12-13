import os
import requests
from datetime import datetime

PAGE_ID = os.environ["FB_PAGE_ID"]
ACCESS_TOKEN = os.environ["FB_PAGE_ACCESS_TOKEN"]
IG_USER_ID = os.environ.get("IG_USER_ID", "")

POSTS = [
    {
        "message": "🏥 CardiTabs — Lucknow ki trusted medical equipment store!\n\n✅ ECG Machines\n✅ BP Monitors\n✅ Pulse Oximeters\n✅ Stethoscopes\n✅ Hospital Furniture\n\nGhar baithe order karein, doorstep delivery!\n📦 Shop now: https://carditabs.com\n\n#CardiTabs #MedicalEquipment #Lucknow #HealthCare"
    },
    {
        "message": "❤️ Dil ka khayal rakhein — CardiTabs ke saath!\n\nHigh-quality ECG machines ab aapke ghar tak.\n🔬 Accurate readings\n⚡ Fast results\n💯 ISO certified products\n\n📲 Order karein: https://carditabs.com\n\n#ECGMachine #HeartHealth #CardiTabs #Lucknow #MedicalDevices"
    },
    {
        "message": "💊 Ghar pe professional health monitoring — CardiTabs!\n\n🩺 Digital BP Monitors — ₹999 se shuru\n🫀 Pulse Oximeters — ₹499 se shuru\n🌡️ Digital Thermometers — ₹299 se shuru\n\nFast delivery all over India!\n🛒 https://carditabs.com\n\n#BPMonitor #PulseOximeter #HomeHealthcare #CardiTabs"
    },
    {
        "message": "🏨 Hospital aur Clinic ke liye best equipment — CardiTabs!\n\n✔️ OT Tables\n✔️ Hospital Beds\n✔️ IV Stands\n✔️ Surgical Instruments\n✔️ Patient Monitors\n\nBulk orders pe special discount!\n📞 Contact: https://carditabs.com\n\n#HospitalEquipment #ClinicSetup #MedicalSupplies #CardiTabs #Lucknow"
    },
    {
        "message": "⭐ CardiTabs — Quality aur Trust ka naam!\n\n10,000+ satisfied customers\n🚚 Pan India delivery\n🔒 100% genuine products\n💬 24/7 customer support\n\nAb medical equipment kharidna hua aasan!\n👉 https://carditabs.com\n\n#CardiTabs #TrustedBrand #MedicalEquipment #OnlineShopping #Lucknow"
    },
    {
        "message": "🩺 Nurse aur Doctor ke liye perfect gift — CardiTabs!\n\n🎁 Stethoscopes\n🎁 Diagnostic Kits\n🎁 BP Monitors\n🎁 Pen Lights\n\nDoctor's Day ya Birthday pe best gift!\n🛒 Shop now: https://carditabs.com\n\n#DoctorsGift #NurseLife #MedicalGifts #CardiTabs #HealthCare"
    },
    {
        "message": "💪 Swasth rahein — CardiTabs ke saath!\n\nGhar pe hi karein health check-up:\n✅ Blood Pressure check\n✅ Oxygen level monitor\n✅ Blood sugar testing\n✅ Temperature check\n\nSab kuch ek jagah pe!\n🌐 https://carditabs.com\n\n#HomeHealthMonitoring #Wellness #CardiTabs #HealthyLife #MedicalDevices"
    },
]

def post_to_facebook(message):
    url = f"https://graph.facebook.com/v18.0/{PAGE_ID}/feed"
    payload = {"message": message, "access_token": ACCESS_TOKEN}
    response = requests.post(url, data=payload)
    result = response.json()
    if "id" in result:
        print(f"✅ Facebook post successful! Post ID: {result['id']}")
        return True
    else:
        print(f"❌ Facebook Error: {result}")
        raise Exception(f"Facebook post failed: {result}")

def post_to_instagram(message):
    if not IG_USER_ID:
        print("⚠️ IG_USER_ID not set — skipping Instagram")
        return False
    image_url = "https://carditabs.com/wp-content/uploads/2024/01/carditabs-logo.png"
    create_url = f"https://graph.facebook.com/v18.0/{IG_USER_ID}/media"
    create_payload = {"image_url": image_url, "caption": message, "access_token": ACCESS_TOKEN}
    create_response = requests.post(create_url, data=create_payload)
    create_result = create_response.json()
    if "id" not in create_result:
        print(f"❌ Instagram media create error: {create_result}")
        raise Exception(f"Instagram media create failed: {create_result}")
    container_id = create_result["id"]
    print(f"📸 Instagram container created: {container_id}")
    publish_url = f"https://graph.facebook.com/v18.0/{IG_USER_ID}/media_publish"
    publish_payload = {"creation_id": container_id, "access_token": ACCESS_TOKEN}
    publish_response = requests.post(publish_url, data=publish_payload)
    publish_result = publish_response.json()
    if "id" in publish_result:
        print(f"✅ Instagram post successful! Post ID: {publish_result['id']}")
        return True
    else:
        print(f"❌ Instagram publish error: {publish_result}")
        raise Exception(f"Instagram publish failed: {publish_result}")

if __name__ == "__main__":
    today = datetime.now().day
    post = POSTS[today % len(POSTS)]
    message = post["message"]
    print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📝 Posting: {message[:60]}...")
    post_to_facebook(message)
    post_to_instagram(message)
