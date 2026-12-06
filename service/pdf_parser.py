# import pdf2image
# import numpy as np
# import layoutparser as lp
# import torch
# import torchvision.ops.boxes as bops
# import matplotlib.pyplot as plt
# import pandas as pd
# import pdfplumber
# import os
# import cv2
# import json
# import urllib3
# import io
# import requests
# import random as rd, time as tm
# import string as ss
# from settings import ip_inner
#
# from service.equation import Equation
# from service.equationtolatex import EquationToLatex
#
# from skimage import transform as tf
# from skimage.color import rgb2gray
# from skimage.util import img_as_ubyte
#
#
# class PdfParser:
#     pdf_name = ""
#     page = 0
#     pdf_index = 0
#     ocr_agent = ""
#     ip_bridge = ip_inner[0]
#     path_save = "static/output/"
#
#     def pdf_parser(self, pdf_url, static, pdf_name):
#         save_dir = "static/output/"
#
#         exist = os.path.exists(f'{save_dir}')
#         if not exist:
#             os.makedirs(f'{save_dir}')
#
#         hour = str(int(tm.time() / 60))
#         code = "".join(rd.choices(ss.ascii_letters + ss.digits, k=5))
#         self.path_save = save_dir + "_".join([hour, code, pdf_name])
#
#         if static:
#             pdf = pdfplumber.open(pdf_url)
#             pil_img = pdf2image.convert_from_path(pdf_url)
#         else:
#             http = urllib3.PoolManager()
#             pdf_file = io.BytesIO()
#             pdf_file.write(http.request("GET", pdf_url).data)
#             pdf = pdfplumber.open(pdf_file)
#             pdf_bytes = requests.get(pdf_url, stream=True).content
#             pil_img = pdf2image.convert_from_bytes(pdf_bytes)
#         self.ocr_agent = lp.TesseractAgent(languages='eng+chi_sim+ind')
#
#         # Threshold should be lowered for OCR document
#         model = lp.Detectron2LayoutModel('lp://PubLayNet/mask_rcnn_X_101_32x8d_FPN_3x/config',
#                                          extra_config=["MODEL.ROI_HEADS.SCORE_THRESH_TEST", 0.4],
#                                          label_map={0: "Text", 1: "Title", 2: "List", 3: "Table", 4: "Figure"})
#         equation_model = lp.Detectron2LayoutModel(
#             'lp://MFD/faster_rcnn_R_50_FPN_3x/config',
#             extra_config=["MODEL.ROI_HEADS.SCORE_THRESH_TEST", 0.3, "MODEL.ROI_HEADS.NMS_THRESH_TEST", 0.2],
#             label_map={1: "Equation"},
#         )
#
#         self.pdf_name = pdf_name
#
#         exist = os.path.exists(f'{self.path_save}')
#         if not exist:
#             os.makedirs(f'{self.path_save}')
#
#         json_data = []
#         for i in range(len(pil_img)):
#             self.pdf_index = i
#             if static:
#                 pil_img = pdf2image.convert_from_path(pdf_url)[self.pdf_index]
#             else:
#                 pil_img = pdf2image.convert_from_bytes(pdf_bytes)[self.pdf_index]
#             np_img = np.asarray(pil_img)
#             np_img = self.preprocess_image(np_img)
#             self.page = pdf.pages[self.pdf_index]
#             layout_result = model.detect(np_img) + equation_model.detect(np_img)
#
#             # Show bounding box
#             # lp.draw_box(np_img, layout_result, box_width=5, box_alpha=0.2, show_element_type=True, show_element_id=True).show()
#
#             # Filter figures
#             figure_blocks = lp.Layout([b for b in layout_result if b.type == 'Figure'])
#
#             for block_id, block in enumerate(figure_blocks):
#                 # segmentation
#                 segmented = block.pad(left=15, right=15, top=5, bottom=5).crop_image(np_img)
#                 # save
#                 plt.imshow(segmented)
#                 plt.savefig(f'{self.path_save}/figure {block_id} {self.page.page_number}.png')
#
#                 json_data.append(self.make_json_data('figure', block_id, block, pil_img, self.page, link_media=[f"{self.ip_bridge}/{self.path_save}/figure {block_id} {self.page.page_number}.png"], file_name=[f"figure {block_id} {self.page.page_number}.png"]))
#
#             # Filter tables
#             table_blocks = lp.Layout([b for b in layout_result if b.type == 'Table'])
#
#             if len(table_blocks) > 0:
#                 exist = os.path.exists(f'{self.path_save}/tables')
#
#                 if not exist:
#                     os.makedirs(f'{self.path_save}/tables')
#
#                 for table_id, table_block in enumerate(table_blocks):
#                     table = self.extract_table(table_id, table_block, pil_img, self.page)
#
#                     if table:
#                         df = pd.DataFrame(table[1:], columns=table[0])
#                         df.to_excel(f"{self.path_save}/tables/table {table_id} {self.page.page_number}.xlsx", index=False)
#
#                     json_data.append(self.make_json_data('table', table_id, table_block, pil_img, self.page, link_media=[f"{self.ip_bridge}/{self.path_save}/table {table_id} {self.page.page_number}.xlsx"], file_name=[f"table {table_id} {self.page.page_number}.xlsx"]))
#
#
#             # Filter only title, text and list
#             text_blocks = lp.Layout([b for b in layout_result if b.type in ['List', 'Title', 'Text']])
#
#             # Filter equation
#             equation = Equation(device='cpu')
#             equation_blocks = equation(image=pil_img)
#             if len(equation_blocks):
#                 latex_ocr = EquationToLatex()
#
#                 for index, equation in enumerate(equation_blocks):
#                     img, latex = self.extract_equation(equation, pil_img, latex_ocr)
#                     json_data.append(self.make_json_data('equation', index, equation, pil_img, self.page, latex))
#
#             # Remove overlapping bounding box
#             for layout_i in text_blocks:
#                 for layout_j in text_blocks:
#                     if layout_i != layout_j:
#                         self.refine(layout_i, layout_j)
#
#             image_width = len(np_img[0])
#
#             column_count = self.is_multiple_columns_page(text_blocks, image_width)
#
#             if column_count > 0:
#                 # Sort element ID of the left column based on y1 coordinate
#                 column_blocks = []
#                 for x in range(column_count):
#                     left_interval = lp.Interval((image_width / column_count) * x,
#                                                 (image_width / column_count) * (x + 1), axis='x').put_on_canvas(np_img)
#                     column = text_blocks.filter_by(left_interval, center=True)._blocks
#                     column_blocks += sorted(column, key=lambda b: b.coordinates[1])
#                 # Sorting
#                 text_blocks = lp.Layout([b.set(id=idx) for idx, b in enumerate(column_blocks)])
#             else:
#                 interval = lp.Interval(0, image_width, axis='x').put_on_canvas(np_img)
#                 the_blocks = text_blocks.filter_by(interval, center=True)._blocks
#                 the_blocks = sorted(the_blocks, key=lambda b: b.coordinates[1])
#
#                 # Sorting
#                 text_blocks = lp.Layout([b.set(id=idx) for idx, b in enumerate(the_blocks)])
#
#             text_blocks = lp.Layout([b for b in text_blocks if b.type in ['List', 'Title', 'Text']])
#
#             # lp.draw_box(np_img, text_blocks, box_width=5, box_alpha=0.2, show_element_type=True, show_element_id=True).show()
#
#             for i, block in enumerate(text_blocks):
#                 # Perform Non OCR (For vector PDF)
#                 text = self.extract_text_without_ocr(block, pil_img, self.page)
#
#                 # Perform OCR (For image PDF)
#                 # Crop image around the detected layout
#                 segment_image = (block
#                                 .pad(left=15, right=15, top=5, bottom=5)
#                                 .crop_image(np_img))
#
#                 text = self.extract_text_with_ocr(segment_image)
#
#                 json_data.append(self.make_json_data(block.type, i, block, pil_img, self.page, text))
#
#                 # Save OCR result
#                 block.set(text=text, inplace=True)
#
#             ocr_result = []
#
#             # for txt in text_blocks:
#             #     ocr_result.append(txt.text)
#             #
#             # text_file = open(f"{self.path_save}/ocr.txt", "w", encoding="utf-8")
#             # text_file.writelines(ocr_result)
#             # text_file.close()
#             #
#             # file_path = f"{self.path_save}/result.json"
#             # json_string = json.dumps(json_data)
#             # with open(file_path, 'w') as file:
#             #     file.write(json_string)
#
#         return json_data
#
#
#
#     def set_coordinate(self, data):
#         x1 = data.block.x_1
#         y1 = data.block.y_1
#         x2 = data.block.x_2
#         y2 = data.block.y_2
#
#         return torch.tensor([[x1, y1, x2, y2]], dtype=torch.float)
#
#
#     def compute_iou(self, box_1, box_2):
#         return bops.box_iou(box_1, box_2)
#
#
#     def compute_area(self, box):
#         width = box.tolist()[0][2] - box.tolist()[0][0]
#         length = box.tolist()[0][3] - box.tolist()[0][1]
#         area = width * length
#
#         return area
#
#
#     def merge(self, current_block, other_block):
#         current_block.block.x_1 = min(current_block.block.x_1, other_block.block.x_1)
#         current_block.block.y_1 = min(current_block.block.y_1, other_block.block.y_1)
#         current_block.block.x_2 = max(current_block.block.x_2, other_block.block.x_2)
#         current_block.block.y_2 = max(current_block.block.y_2, other_block.block.y_2)
#
#
#     def refine(self, block_1, block_2):
#         bb1 = self.set_coordinate(block_1)
#         bb2 = self.set_coordinate(block_2)
#
#         iou = self.compute_iou(bb1, bb2)
#
#         # if iou.tolist()[0][0] != 0:
#         if iou.tolist()[0][0] >= 0.04:
#             if block_1.type == block_2.type:
#                 self.merge(current_block=block_1, other_block=block_2)
#
#                 block_2.set(type='None', inplace=True)
#             else:
#                 a1 = self.compute_area(bb1)
#                 a2 = self.compute_area(bb2)
#
#                 # s1 = block_1.score
#                 # s2 = block_2.score
#
#                 block_2.set(type='None', inplace=True) \
#                     if a1 > a2 else block_1.set(type='None', inplace=True)
#
#
#     def trim(image):
#         # Convert the image to grayscale
#         gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
#
#         # Threshold the image to get a binary image
#         _, thresh = cv2.threshold(gray_image, 1, 255, cv2.THRESH_BINARY)
#
#         # Find contours of the objects in the binary image
#         contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
#
#         # Get the bounding box of the largest contour (assuming it's the document)
#         largest_contour = max(contours, key=cv2.contourArea)
#         x, y, w, h = cv2.boundingRect(largest_contour)
#
#         # Crop the image using the bounding box
#         cropped_image = image[y:y + h, x:x + w]
#
#         return cropped_image
#
#
#     def deskew(self, image):
#         gray_image = rgb2gray(image)
#
#         # Use Hough transform to detect lines in the image
#         edges = cv2.Canny((gray_image * 255).astype(np.uint8), 50, 150, apertureSize=3)
#         lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=100, minLineLength=100, maxLineGap=10)
#
#         # Compute the rotation angle based on the detected lines
#         angles = []
#
#         if lines is not None:
#             for line in lines:
#                 x1, y1, x2, y2 = line[0]
#                 angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
#                 angles.append(angle)
#             rotation_angle = np.median(angles)
#
#             # Rotate the image to deskew
#             rotated_image = tf.rotate(image, rotation_angle, resize=True, mode='reflect')
#
#             return img_as_ubyte(rotated_image)
#
#         return image
#
#
#     def crop(self, element, pil_image, pdf_page):
#         # Get the dimensions of the PDF page
#         pdf_width, pdf_height = pdf_page.width, pdf_page.height
#         image_width, image_height = pil_image.size
#         x_min, y_min, x_max, y_max = element.block.x_1, element.block.y_1, element.block.x_2, element.block.y_2
#
#         # Normalizing coordinates to be in range [0,1]
#         x_min = x_min / image_width
#         x_max = x_max / image_width
#         y_min = y_min / image_height
#         y_max = y_max / image_height
#
#         # Calculate the coordinates for text extraction based on the TextElement
#         x_min_coord = int(x_min * pdf_width)
#         y_min_coord = int(y_min * pdf_height)
#         x_max_coord = int(x_max * pdf_width)
#         y_max_coord = int(y_max * pdf_height)
#
#         # Define the bounding box for cropping the PDF page
#         return x_min_coord, y_min_coord, x_max_coord, y_max_coord
#
#
#     def preprocess_image(self, image):
#         image = self.deskew(image)
#
#         return image
#
#
#     def extract_text_with_ocr(self, image):
#         ocr_text = self.ocr_agent.detect(image)
#
#         return ocr_text
#
#
#     def extract_equation(self, equation, pil_image, latex_ocr):
#         left = int(equation["x1"] * pil_image.width)
#         right = int(equation["x2"] * pil_image.width)
#         upper = int(equation["y1"] * pil_image.height)
#         lower = int(equation["y2"] * pil_image.height)
#
#         # Crop the image based on the coordinates
#         equation_image = pil_image.crop((left, upper, right, lower))
#
#         # equation_image.show()
#
#         # Convert the cropped equation image to LaTeX using the OCR model
#         latex_text = latex_ocr(equation_image)
#
#         return equation_image, latex_text
#
#
#     def extract_table(self, table_id, table_block, pil_image, pdf_page):
#         def debug_table(ts):
#             found_table = cropped_page.find_table(ts) if ts is not None else cropped_page.find_table()
#
#             im = self.page.to_image().debug_table(found_table)
#             im.save(f'{self.path_save}/tables/{table_id} {self.page.page_number}.png', format="PNG")
#
#         # Define the bounding box for cropping the PDF page
#         rectangle = self.crop(table_block, pil_image, pdf_page)
#
#         # Add a bit padding
#         padded_rectangle = (rectangle[0] - 5, rectangle[1] - 5, rectangle[2] + 5, rectangle[3] + 5)
#
#         cropped_page = pdf_page.crop(padded_rectangle)
#
#         # cropped_page.to_image().show()
#
#         extracted_table = cropped_page.extract_table()
#
#         # We have table but not detected using extract_table, we assume the table is missing edges
#         # Naive approach
#         if extracted_table is None:
#             table_settings = {
#                 'vertical_strategy': 'text',
#                 'horizontal_strategy': 'text'
#             }
#
#             try:
#                 debug_table(ts=table_settings)
#             except AttributeError:
#                 pass
#
#             explicit_extracted_table = cropped_page.extract_table(table_settings)
#
#             return explicit_extracted_table
#         else:
#             debug_table(ts=None)
#
#             return extracted_table
#
#
#     def extract_text_without_ocr(self, text_block, pil_image, pdf_page):
#         # Define the bounding box for cropping the PDF page
#         rectangle = self.crop(text_block, pil_image, pdf_page)
#
#         # Crop the PDF page based on the bounding box
#         cropped_pdf_page = pdf_page.crop(rectangle)
#
#         # Extract text from the cropped PDF page
#         extracted_text = cropped_pdf_page.extract_text(x_tolerance=1.5)
#
#         return extracted_text
#
#     def is_multiple_columns_page(self, element_blocks, page_width):
#         num_of_two_columns = 0
#         column_blocks = [b for b in element_blocks if b.type in ['Text', 'List']]
#
#         divider = 2
#         for block in column_blocks:
#             half_page = page_width / divider
#             block_width = block.block.x_2 - block.block.x_1
#
#             while block_width < half_page:
#                 half_page = page_width / divider
#                 block_width = block.block.x_2 - block.block.x_1
#                 num_of_two_columns += 1
#                 divider += 1
#
#         return num_of_two_columns
#
#     def split_paragraph(self, paragraph, max_chars):
#         words = paragraph.split()
#         total_chars = len(paragraph)
#         current_chars = 0
#         result_paragraphs = []
#
#         current_paragraph = []
#         for word in words:
#             if current_chars + len(word) <= max_chars:
#                 current_paragraph.append(word)
#                 current_chars += len(word) + 1  # 1 for the space between words
#             else:
#                 result_paragraphs.append(' '.join(current_paragraph))
#                 current_paragraph = [word]
#                 current_chars = len(word) + 1
#
#         result_paragraphs.append(' '.join(current_paragraph))
#
#         return result_paragraphs
#
#     def make_json_data(self, type, block_id, element_block, pil_image, pdf_page, content="", link_media=[], file_name=[]):
#         rectangle = []
#         if type == 'equation':
#             rectangle.append(element_block['x1'])
#             rectangle.append(element_block['y1'])
#             rectangle.append(element_block['x2'])
#             rectangle.append(element_block['y2'])
#         else:
#             rectangle = self.crop(element_block, pil_image, pdf_page)
#
#         if len(content) > 500:
#             chunk = self.split_paragraph(content, 1000)
#         else:
#             chunk = [content]
#
#         element = {}
#         element['content'] = content
#         element['type'] = type
#         element['bbox'] = [rectangle[0], rectangle[1], rectangle[2], rectangle[3]]
#         element['page'] = pdf_page.page_number
#         element['media'] = []
#         element['chunk'] = chunk
#         for i, media in enumerate(link_media):
#             element['media'].append({
#                 "name": type+" "+str(block_id),
#                 "tag": type.lower()+'-'+str(block_id),
#                 "file": media,
#                 "file_name": file_name[i]
#             })
#
#         return element