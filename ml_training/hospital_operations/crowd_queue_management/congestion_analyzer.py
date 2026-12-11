
class CongestionAnalyzer:

    def __init__(
        self,
        moderate_limit=4,
        high_limit=8,
        critical_limit=13
    ):
        self.moderate_limit = moderate_limit
        self.high_limit = high_limit
        self.critical_limit = critical_limit

        self.peak_count = 0
        self.previous_level = None

        print("Congestion Analyzer initialized.")

    def classify(self, people_count):

        if people_count >= self.critical_limit:
            return "CRITICAL", (0, 0, 255)

        elif people_count >= self.high_limit:
            return "HIGH", (0, 100, 255)

        elif people_count >= self.moderate_limit:
            return "MODERATE", (0, 255, 255)

        return "LOW", (0, 200, 0)

    def analyze(self, detections, polygon):

        import cv2

        people_inside = []

        for detection in detections:

            x1, y1, x2, y2 = detection["bbox"]

            # Use the bottom-center point of each person.
            foot_x = int((x1 + x2) / 2)
            foot_y = int(y2)

            inside = cv2.pointPolygonTest(
                polygon,
                (foot_x, foot_y),
                False
            )

            if inside >= 0:
                people_inside.append(detection)

        current_count = len(people_inside)

        self.peak_count = max(
            self.peak_count,
            current_count
        )

        level, color = self.classify(current_count)

        alert_changed = (
            self.previous_level is not None
            and self.previous_level != level
        )

        self.previous_level = level

        return {
            "people_count": current_count,
            "peak_count": self.peak_count,
            "level": level,
            "color": color,
            "alert_changed": alert_changed,
            "people": people_inside
        }
