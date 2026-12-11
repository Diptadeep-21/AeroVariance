"""
Citizen Advisory Service

Generates health advisories based on CPCB (and fallback) AQI categories.
"""

from typing import Dict


class AdvisoryService:
    def __init__(self):
        self.rules = {
            "Good": {
                "risk": "Low",
                "color": "#22c55e",
                "message": "Air quality is clean and poses minimal risk. Ideal conditions for outdoor activities.",
                "mask": False,
                "outdoor": "Safe",
            },
            "Satisfactory": {
                "risk": "Low",
                "color": "#84cc16",
                "message": "Acceptable air quality. Sensitive individuals should remain attentive to mild respiratory symptoms.",
                "mask": False,
                "outdoor": "Safe",
            },
            "Moderate": {
                "risk": "Medium",
                "color": "#facc15",
                "message": "Moderate pollution levels. People with asthma, heart disease, or children should reduce prolonged outdoor exertion.",
                "mask": False,
                "outdoor": "Limited",
            },
            "Unhealthy for Sensitive Groups": {
                "risk": "Medium",
                "color": "#facc15",
                "message": "Sensitive groups should limit prolonged outdoor activity.",
                "mask": False,
                "outdoor": "Limited",
            },
            "Poor": {
                "risk": "High",
                "color": "#f97316",
                "message": "Poor air quality. Wear an N95 mask outdoors, avoid heavy exercise, and keep windows closed during peak traffic.",
                "mask": True,
                "outdoor": "Avoid",
            },
            "Unhealthy": {
                "risk": "High",
                "color": "#f97316",
                "message": "Wear an N95 mask outdoors and avoid strenuous activity.",
                "mask": True,
                "outdoor": "Avoid",
            },
            "Very Poor": {
                "risk": "Very High",
                "color": "#dc2626",
                "message": "Very Poor air quality — respiratory risk on prolonged exposure. Stay indoors, run HEPA filtration, and wear an N95 mask if commuting.",
                "mask": True,
                "outdoor": "Avoid",
            },
            "Very Unhealthy": {
                "risk": "Very High",
                "color": "#dc2626",
                "message": "Stay indoors if possible. High health risk.",
                "mask": True,
                "outdoor": "Avoid",
            },
            "Severe": {
                "risk": "Very High",
                "color": "#9f1239",
                "message": "Severe air emergency. Avoid all outdoor physical exertion; keep children, elderly, and respiratory patients indoors with air purification.",
                "mask": True,
                "outdoor": "Emergency Indoor",
            },
            "Hazardous": {
                "risk": "Very High",
                "color": "#9f1239",
                "message": "Hazardous air quality. Stay indoors and avoid outdoor exposure.",
                "mask": True,
                "outdoor": "Emergency Indoor",
            },
        }

    def get_advisory(self, category: str) -> Dict:
        return self.rules.get(
            category,
            {
                "risk": "Medium",
                "color": "#6b7280",
                "message": "Monitor local air quality updates and take standard precautions.",
                "mask": False,
                "outdoor": "Limited",
            },
        )


advisory_service = AdvisoryService()
