import os
import requests
from datetime import datetime
import random

PAGE_ID = os.environ["FB_PAGE_ID"]
ACCESS_TOKEN = os.environ["FB_PAGE_ACCESS_TOKEN"]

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

def post_to_facebook():
    today = datetime.now().day
    post = POSTS[today % len(POSTS)]

    url = f"https://graph.facebook.com/v18.0/{PAGE_ID}/feed"
    payload = {
        "message": post["message"],
        "access_token": ACCESS_TOKEN,
    }

    response = requests.post(url, data=payload)
    result = response.json()

    if "id" in result:
        print(f"✅ Post successful! Post ID: {result['id']}")
        print(f"Posted on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print(f"❌ Error: {result}")
        raise Exception(f"Facebook post failed: {result}")

if __name__ == "__main__":
    post_to_facebook()
