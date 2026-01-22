"""pdf2txt.py：
使用 pdfminer 解析 PDF（指定行距/框合并参数），按页遍历文本框，将文字写到目标 txt；
把规范 PDF 转成 data/input_text.txt。"""


import pdfminer
from pdfminer.pdfparser import PDFParser
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfpage import PDFPage, PDFTextExtractionNotAllowed
from pdfminer.pdfinterp import PDFResourceManager, PDFPageInterpreter
from pdfminer.pdfdevice import PDFDevice
from pdfminer.layout import LAParams
from pdfminer.converter import PDFPageAggregator

def parserpdf(file_name, save_name):
    fp = open(file_name, 'rb')
    output = open(save_name,'w+')
    parser = PDFParser(fp)
    document = PDFDocument(parser)

    if not document.is_extractable:
        raise PDFTextExtractionNotAllowed
    rsrcmgr = PDFResourceManager()

    laparams = LAParams(
        char_margin=10.0,
        line_margin=0.2,
        boxes_flow=0.2,
        all_texts=False,
    )

    device = PDFPageAggregator(rsrcmgr, laparams=laparams)
    interpreter = PDFPageInterpreter(rsrcmgr, device)

    for page in PDFPage.create_pages(document):
        # read the page into a layout object
        interpreter.process_page(page)
        layout = device.get_result()
        for obj in layout._objs:
            if isinstance(obj, pdfminer.layout.LTTextBoxHorizontal):
                results = obj.get_text()
                output.write(results)
    print("完成")

if __name__ == '__main__':
    input_path = '../../规范/《钢质海船入级规范》2021.pdf'
    output_path = '../../data/input_text.txt'
    print("开始")
    parserpdf(input_path, output_path)













