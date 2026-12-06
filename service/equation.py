# import PIL
# from typing import Union, List
# from cnstd import LayoutAnalyzer
#
#
# class Equation:
#     def __init__(self, device='cpu'):
#         # Load the pre-trained Layout Analyzer from CNSTD
#         self.model = LayoutAnalyzer(model_name='mfd', device=device)
#
#     def __call__(self, image: PIL.Image, pipeline_step: Union[int, None] = None):
#         # Use the loaded model to detect equations in the given image
#         equations = self.model(image)
#         elements = []
#
#         # Getting image width and height
#         width, height = image.size
#
#         for equation in equations:
#             # Getting position values
#             x_min, y_min = equation['box'][0]
#             x_max, y_max = equation['box'][2]
#
#             # Verify if x_min is less than x_max and y_min is less than y_max
#             if x_min >= x_max or y_min >= y_max:
#                 raise ValueError("Invalid coordinates: x_min should be less than x_max and y_min should be less than y_max")
#
#             # Normalizing coordinates to be in range [0,1]
#             x_min = x_min/width
#             x_max = x_max/width
#             y_min = y_min/height
#             y_max = y_max/height
#
#             # Verifying if the equation is in the middle of text
#             is_inside_text = bool(equation['type'] == 'embedding')
#
#             elements.append(
#                 {
#                     'x1': x_min,
#                     'y1': y_min,
#                     'x2': x_max,
#                     'y2': y_max,
#                     'is_inside_text': is_inside_text
#                 }
#             )
#
#         return elements
#
