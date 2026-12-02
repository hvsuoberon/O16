import base64
import calendar
import io
import os
import re
from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools.misc import xlsxwriter


class Form2307(models.TransientModel):
    _name = 'fmis.form.2307'
    _description = 'BIR Form 2307'

    disbursement_id = fields.Many2one('fmis.disbursement', required=True)
    date_from = fields.Date(required=True)
    date_to = fields.Date(required=True)
    payee_name = fields.Char(required=True)
    payee_tin = fields.Char(required=True)
    payee_address = fields.Char(required=True)
    payee_zip = fields.Char()
    foreign_address = fields.Char()
    payor_name = fields.Char(required=True)
    payor_tin = fields.Char(required=True)
    payor_address = fields.Char(required=True)
    payor_zip = fields.Char()
    report_data = fields.Char(readonly=True)
    file_name = fields.Binary(readonly=True)

    @api.onchange('disbursement_id')
    def _onchange_disbursement(self):
        d = self.disbursement_id
        if not d:
            return
        day = d.date or fields.Date.context_today(self)
        month = ((day.month - 1) // 3) * 3 + 1
        self.date_from = date(day.year, month, 1)
        self.date_to = date(day.year, month + 2, calendar.monthrange(day.year, month + 2)[1])
        self.payee_name = d.payee
        self.payee_tin = self.payee_address = self.payee_zip = self.foreign_address = False
        p = d.bank_id.partner_id
        if p and (p.name or '').strip().casefold() == (d.payee or '').strip().casefold():
            self.payee_tin = p.vat
            self.payee_address = self._address(p)
            self.payee_zip = p.zip
        c = d.advice_id.company_id or self.env.company
        self.payor_name = c.name
        self.payor_tin = c.vat
        self.payor_address = self._address(c.partner_id)
        self.payor_zip = c.zip

    @staticmethod
    def _address(p):
        return ', '.join(filter(None, [p.street, p.street2, p.city, p.state_id.name, p.country_id.name]))

    def _values(self):
        self.ensure_one()
        d = self.disbursement_id
        d.check_access_rights('read')
        d.check_access_rule('read')
        if not d.date or not self.date_from <= d.date <= self.date_to or self.date_from > self.date_to:
            raise UserError(_('The transaction date must be within the reporting period.'))
        if (self.date_from.year, (self.date_from.month-1)//3) != (self.date_to.year, (self.date_to.month-1)//3):
            raise UserError(_('Select a period within one calendar quarter.'))
        if d.state == 'draft':
            raise UserError(_('Confirm the disbursement before generating Form 2307.'))
        for tin in (self.payee_tin, self.payor_tin):
            if len(re.sub(r'\D', '', tin or '')) not in (9, 12, 13):
                raise UserError(_('Enter a valid 9, 12 or 13 digit TIN.'))
        rows = {'A': [], 'B': []}
        seen = set()
        for atc, tax in [(d.atc_1, d.atc_1_amt), (d.atc_2, d.atc_2_amt)]:
            if not atc:
                continue
            code = (atc.name or '').strip().upper()
            if code in seen or atc.category == 'view' or not code.startswith(('WI','WC','WB','WV')):
                raise UserError(_('Invalid or duplicate ATC: %s') % code)
            seen.add(code)
            amounts = [0.0] * 3
            amounts[(d.date.month-1)%3] = round(d.base_amount, 2)
            rows['A' if code.startswith(('WI','WC')) else 'B'].append([atc.description or code, code, *amounts, sum(amounts), round(tax,2)])
        if not seen:
            raise UserError(_('No withholding ATC is configured.'))
        return rows

    def _template(self):
        return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'assets', 'form_2307.pdf')

    def _pdf(self, rows):
        try:
            from PyPDF2 import PdfReader, PdfWriter
            legacy_pdf = False
        except ImportError:
            from PyPDF2 import PdfFileReader as PdfReader, PdfFileWriter as PdfWriter
            legacy_pdf = True
        from reportlab.pdfgen import canvas
        from reportlab.lib.utils import simpleSplit
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=(612,936))
        # Coordinates measured on the supplied form, scaled from its page preview.
        def put(x,y,w,h,value,size=9):
            value = str(value or '')
            x,y,w,h = x*612/768,y*936/1024,w*612/768,h*936/1024
            while size > 5 and c.stringWidth(value,'Helvetica',size)>w-3:
                size -= .5
            if c.stringWidth(value,'Helvetica',size)>w-3:
                raise UserError(_('Text too long for Form 2307: %s') % value)
            c.setFont('Helvetica',size)
            c.drawString(x+2,936-y-h/2-size/3,value)
        def digits(x,y,w,h,value,groups):
            s=re.sub(r'\D','',value or '')
            pos=0
            for start,width,count in groups:
                for i in range(count):
                    if pos<len(s):
                        put(start+i*width/count,y,width/count,h,s[pos],8)
                    pos+=1
        for x,day in [(184,self.date_from),(501,self.date_to)]:
            digits(x,117,135,18,day.strftime('%m%d%Y'),[(x,135,8)])
        for y,tin in [(153,self.payee_tin),(285,self.payor_tin)]:
            digits(255,y,293,18,tin,[(255,50,3),(322,50,3),(388,50,3),(454,94,4)])
        for x,y,w,h,v in [(34,184,714,18,self.payee_name),(34,217,643,18,self.payee_address),(684,217,64,18,self.payee_zip),(34,249,714,18,self.foreign_address),(34,316,714,18,self.payor_name),(34,349,643,18,self.payor_address),(684,349,64,18,self.payor_zip)]:
            put(x,y,w,h,v)
        for section,start,total in [('A',415,571),('B',609,766)]:
            for i,row in enumerate(rows[section]):
                for j,(x,w) in enumerate([(14,203),(217,55),(272,92),(364,94),(458,94),(552,92),(644,110)]):
                    put(x,start+i*15.7,w,15.7,row[j] if j<2 else format(row[j],',.2f'),8)
            for j,(x,w) in enumerate([(272,92),(364,94),(458,94),(552,92),(644,110)],2):
                put(x,total,w,15,sum(r[j] for r in rows[section]) and format(sum(r[j] for r in rows[section]),',.2f') or '0.00',8)
        c.save(); buf.seek(0)
        out = io.BytesIO()
        with open(self._template(), "rb") as template:
            reader = PdfReader(template)
            overlay = PdfReader(buf)
            writer = PdfWriter()
            if legacy_pdf:
                page = reader.getPage(0)
                page.mergePage(overlay.getPage(0))
                writer.addPage(page)
                writer.addPage(reader.getPage(1))
            else:
                page = reader.pages[0]
                page.merge_page(overlay.pages[0])
                writer.add_page(page)
                writer.add_page(reader.pages[1])
            writer.write(out)
        return out.getvalue()

    def _excel(self, rows):
        out=io.BytesIO(); wb=xlsxwriter.Workbook(out, {'in_memory':True,'strings_to_formulas':False,'strings_to_urls':False})
        ws=wb.add_worksheet('Form 2307'); ws.set_paper(5); ws.set_portrait(); ws.fit_to_pages(1,1); ws.hide_gridlines(2)
        ws.set_margins(.2,.2,.2,.2); ws.set_column('A:A',36); ws.set_column('B:B',10); ws.set_column('C:G',16)
        head=wb.add_format({'bold':True,'align':'center','valign':'vcenter','text_wrap':True,'border':1,'bg_color':'#D9D9D9','font_size':10})
        cell=wb.add_format({'border':1,'text_wrap':True,'valign':'vcenter','font_size':10}); num=wb.add_format({'border':1,'num_format':'#,##0.00','font_size':10})
        def band(r,s): ws.merge_range(r,0,r,6,s,head)
        band(0,'Republic of the Philippines • Department of Finance • Bureau of Internal Revenue'); ws.set_row(0,28)
        band(1,'BIR Form 2307 | January 2018 (ENCS)'); band(2,'Certificate of Creditable Tax Withheld at Source'); ws.set_row(2,25)
        band(3,'1  For the Period: '+self.date_from.strftime('%m/%d/%Y')+' to '+self.date_to.strftime('%m/%d/%Y'))
        band(4,'Part I – Payee Information')
        for r,label,value in [(5,'2 TIN',self.payee_tin),(6,'3 Payee Name',self.payee_name),(7,'4 Registered Address',self.payee_address),(8,'4A ZIP Code',self.payee_zip),(9,'5 Foreign Address',self.foreign_address),(11,'6 TIN',self.payor_tin),(12,'7 Payor Name',self.payor_name),(13,'8 Registered Address',self.payor_address),(14,'8A ZIP Code',self.payor_zip)]:
            ws.write(r,0,label,cell); ws.merge_range(r,1,r,6,value or '',cell); ws.set_row(r,24)
        band(10,'Part II – Payor Information'); band(15,'Part III – Details of Monthly Income Payments and Taxes Withheld')
        ws.write_row(16,0,['Income Payments Subject to Expanded Withholding Tax','ATC','1st Month of Quarter','2nd Month of Quarter','3rd Month of Quarter','Total','Tax Withheld for Quarter'],head); ws.set_row(16,42)
        for section,start in [('A',17),('B',29)]:
            if section=='B': band(28,'Money Payments Subject to Withholding of Business Tax (Government & Private)')
            for i in range(10):
                r=start+i; ws.set_row(r,22)
                for j in range(7): ws.write_blank(r,j,None,cell if j<2 else num)
                if i<len(rows[section]):
                    row=rows[section][i]; ws.write_row(r,0,row[:2],cell); ws.write_row(r,2,row[2:5],num); ws.write_formula(r,5,'=SUM(C%d:E%d)'%(r+1,r+1),num,row[5]); ws.write_number(r,6,row[6],num)
            r=start+10; ws.merge_range(r,0,r,1,'Total',head)
            for j,col in enumerate('CDEFG',2): ws.write_formula(r,j,'=SUM(%s%d:%s%d)'%(col,start+1,col,r),num,sum(v[j] for v in rows[section]))
        ws.merge_range(40,0,40,6,'We declare under the penalties of perjury that this certificate has been made in good faith, verified by us, and to the best of our knowledge and belief, is true and correct, pursuant to the provisions of the National Internal Revenue Code, as amended, and the regulations issued under authority thereof. Further, we give our consent to the processing of our information as contemplated under the Data Privacy Act of 2012 (R.A. No. 10173) for legitimate and lawful purposes.',cell); ws.set_row(40,65)
        for r,role in [(41,'Payor'),(45,'Payee')]:
            ws.merge_range(r,0,r,6,'',cell); ws.set_row(r,30); band(r+1,'Signature over Printed Name of '+role+'/Authorized Representative/Tax Agent (Title/Designation and TIN)'); ws.set_row(r+1,28); band(r+2,'Tax Agent Accreditation No. / Attorney’s Roll No.     |     Date of Issue     |     Date of Expiry')
        band(44,'CONFORME'); band(48,'BIR Data Privacy: www.bir.gov.ph'); ws.print_area(0,0,48,6)
        wb.close(); return out.getvalue()

    def _download(self, extension):
        rows=self._values()
        try:
            data=self._pdf(rows) if extension=='pdf' else self._excel(rows)
        except ImportError as exc:
            raise UserError(_('Missing report dependency: %s') % exc)
        self.write({'file_name':base64.b64encode(data),'report_data':'BIR 2307 - %s.%s'%(self.disbursement_id.name or self.disbursement_id.id,extension)})
        return {'type':'ir.actions.act_url','url':'/web/content?model=fmis.form.2307&id=%s&field=file_name&filename_field=report_data&download=true'%self.id,'target':'self'}

    def print_report(self):
        return self._download('xlsx')

    def print_pdf(self):
        return self._download('pdf')
