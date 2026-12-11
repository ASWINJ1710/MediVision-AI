
import cv2


class BoundingBoxVisualizer:

    def __init__(self):
        self.box_thickness = 2
        self.font = cv2.FONT_HERSHEY_SIMPLEX
        self.font_scale = 0.55
        self.text_thickness = 1

    def get_person_color(self, track_id):
        # Consistent color for each tracking ID
        colors = [
            (255, 180, 50),
            (50, 220, 120),
            (220, 100, 255),
            (50, 200, 255),
            (255, 100, 100),
            (180, 220, 50),
            (100, 150, 255),
        ]

        return colors[int(track_id) % len(colors)]

    def draw(self, frame, detections):
        output = frame.copy()

        for person in detections:
            x1, y1, x2, y2 = person["bbox"]
            track_id = person["track_id"]
            person_id = person["person_id"]
            confidence = person["confidence"]

            color = self.get_person_color(track_id)

            # Standard medium-thin bounding box
            cv2.rectangle(
                output,
                (x1, y1),
                (x2, y2),
                color,
                self.box_thickness
            )

            # Person ID and confidence label
            label = f"{person_id} | {confidence:.2f}"

            (text_width, text_height), baseline = cv2.getTextSize(
                label,
                self.font,
                self.font_scale,
                self.text_thickness
            )

            label_top = max(0, y1 - text_height - baseline - 8)

            cv2.rectangle(
                output,
                (x1, label_top),
                (x1 + text_width + 8, y1),
                color,
                -1
            )

            cv2.putText(
                output,
                label,
                (x1 + 4, y1 - baseline - 4),
                self.font,
                self.font_scale,
                (255, 255, 255),
                self.text_thickness,
                cv2.LINE_AA
            )

        return output
