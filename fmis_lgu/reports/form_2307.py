import time
import xlsxwriter
import base64
from io import StringIO
from datetime import datetime, timedelta
from odoo.osv import expression

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from xlsxwriter.utility import xl_col_to_name


class AgentSOA(models.TransientModel):
    _name = 'fmis.form.2307'
    _description = 'Form 2307'

    disbursement_id = fields.Many2one('fmis.disbursement', string="Disbursement")
    report_data = fields.Char('Name', readonly=True, track_visibility='onchange')
    file_name = fields.Binary('Report', readonly=True)

    def print_report(self):
        # Initiate the file class
        file = StringIO()
        output_filename = 'Form 2307 ' + self.disbursement_id.name  + '.xlsx'
        wb = xlsxwriter.Workbook('/tmp/' + output_filename)

        frmt = self.ws_format(wb)

        ws_s = wb.add_worksheet('Page 1')
        self.ws_2307(wb, frmt, ws_s)

        # Closing the Excel Workbook
        wb.close()

        file = open('/tmp/' + output_filename, "rb")
        file_data = file.read()
        out = base64.encodebytes(file_data)

        self.write({'file_name': out,
                    'report_data': output_filename,
                    })
        return {
            'context': self.env.context,
            'name': 'Agent SOA',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'fmis.form.2307',
            'res_id': self.id,
            'type': 'ir.actions.act_window',
            'target': 'new',
        }

    def ws_2307(self, wb, frmt, ws):
        # Get data first before creating worksheet

        ws.set_paper(1)  # Letter paper
        ws.set_portrait()

        # ws.freeze_panes('A8')
        ws.fit_to_pages(1, 0)

        # ws.repeat_rows(5,6)

        # ws.set_footer(
        #     '&LPage &P of &N' + '&CFilename: &F' + '&RTimestamp: &D &T')

        # Set Column Width
        ws.set_column('A:AN', 3)
        ws.set_row(0, 10)

        ws.merge_range(1, 0, 1, 39, 'Republic of the Philippines')
        ws.merge_range(2, 0, 2, 39, 'Department of Finance')
        ws.merge_range(3, 0, 3, 39, 'Bureau of Internal Revenue')
        # ws.insert_image('B10', 'assets/bir_logo.png', {'x_offset': 15, 'y_offset': 10})

        row = 4
        ws.merge_range(row, 11, row + 4, 27, 'Certificate of Creditable Tax Withheld at Source')
        row += 5
        ws.write(row, 0, 'Fill in all applicable spaces. Mark all appropriate boxes with an "X".')
        row += 1
        ws.set_row(row, 5)
        ws.set_row(row + 1, 15)
        ws.merge_range(row, 0,  row + 2, 0, '1')
        ws.merge_range(row, 1, row + 2, 4, 'For the Period')
        # address = self.env.company.street
        # if self.env.company.street2:
        #     address += ', ' +self.env.company.street2
        # if self.env.company.city:
        #     address += ', ' +self.env.company.city
        # if self.env.company.country_id:
        #     address += ', ' +self.env.company.country_id.name
        #
        # ws.write(0, 0, self.env.company.name, frmt['header_format'])
        # ws.write(1, 0, address, frmt['sub_header_format'])
        #
        # excel_row = 4
        # ws.write(excel_row, 0, "Client's Name", frmt['content_left_format_nb'])
        # ws.merge_range(excel_row, 1, excel_row, 2, firstln['customer'], frmt['content_left_format_bb'])
        #
        # ws.write(excel_row, 6, "Purchase Agreement Number", frmt['content_right_format_nb'])
        # ws.write(excel_row, 7, firstln['pa_no'], frmt['content_left_format_bb'])
        #
        # excel_row += 1
        # ws.write(excel_row, 0, "Agent's Name", frmt['content_left_format_nb'])
        # ws.merge_range(excel_row, 1, excel_row, 2,  firstln['agent'], frmt['content_left_format_bb'])
        #
        # ws.write(excel_row, 6, "Document Date", frmt['content_right_format_nb'])
        # ws.write(excel_row, 7, firstln['date'].strftime('%B %d, %Y'), frmt['content_left_format_bb'])
        #
        # excel_row += 1
        # ws.write(excel_row, 0, "Document Date", frmt['content_left_format_nb'])
        # ws.merge_range(excel_row, 1, excel_row, 2,  self.as_of.strftime('%B %d, %Y'), frmt['content_left_format_bb'])
        #
        # excel_row += 2
        # ws.merge_range(excel_row, 0, excel_row, 7, 'AGENT COMMISSION LEDGER PER CLIENT',frmt['header_format_c'])
        # excel_row += 1
        # ws.merge_range(excel_row, 0, excel_row, 2, 'CLIENT PAYMENT', frmt['content_header_format_lb'])
        # ws.merge_range(excel_row, 3, excel_row, 7, 'AGENT COMMISSION PAYMENT DETAIL', frmt['content_header_format'])
        # excel_row += 1
        # ws.write(excel_row, 0, 'RECEIPT NUMBER', frmt['content_header_format_lb'])
        # ws.write(excel_row, 1, 'RECEIPT DATE', frmt['content_header_format_lb'])
        # ws.write(excel_row, 2, 'AMOUNT PAID', frmt['content_header_format_lb'])
        # ws.write(excel_row, 3, 'NET COMMISSION PAID', frmt['content_header_format'])
        # ws.write(excel_row, 4, 'SM PAID NUMBER', frmt['content_header_format'])
        # ws.write(excel_row, 5, 'NCV NUMBER', frmt['content_header_format'])
        # ws.write(excel_row, 6, 'DATE OF PAYMENT', frmt['content_header_format'])
        # ws.write(excel_row, 7, 'NCV STATUS', frmt['content_header_format'])
        # excel_row += 1
        # for dta in dtas:
        #     if len(dtas[dta]) == 1:
        #         rec = dtas[dta][0]
        #         ws.write(excel_row, 0, rec['or_number'], frmt['content_center_format'])
        #         ws.write(excel_row, 1, rec['or_date'], frmt['date_center_format'])
        #         ws.write(excel_row, 2, rec['pay_amount'], frmt['content_right_format'])
        #         ws.write(excel_row, 3, rec['net_comm'], frmt['content_right_format'])
        #         ws.write(excel_row, 4, rec['desc'], frmt['content_center_format'])
        #         ws.write(excel_row, 5, rec['name'], frmt['content_left_format'])
        #         ws.write(excel_row, 6, rec['release_date'], frmt['date_center_format'])
        #         ws.write(excel_row, 7, rec['state'], frmt['date_center_format'])
        #         excel_row += 1
        #     else:
        #         chk_print = 1
        #         mrg_row = len(dtas[dta]) - 1
        #         for rec in dtas[dta]:
        #             ws.write(excel_row, 0, rec['or_number'], frmt['content_center_format'])
        #             ws.write(excel_row, 1, rec['or_date'], frmt['date_center_format'])
        #             ws.write(excel_row, 2, rec['pay_amount'], frmt['content_right_format'])
        #
        #             if chk_print == 1:
        #                 ws.merge_range(excel_row, 3, excel_row + mrg_row, 3, rec['net_comm'], frmt['content_right_format'])
        #                 ws.merge_range(excel_row, 4, excel_row + mrg_row, 4, rec['desc'], frmt['content_center_format'])
        #                 ws.merge_range(excel_row, 5, excel_row + mrg_row, 5, rec['name'], frmt['content_left_format'])
        #                 ws.merge_range(excel_row, 6, excel_row + mrg_row, 6, rec['release_date'], frmt['date_center_format'])
        #                 ws.merge_range(excel_row, 7, excel_row + mrg_row, 7, rec['state'], frmt['content_center_format'])
        #
        #             chk_print += 1
        #             excel_row += 1
        #
        # excel_row += 4
        # ws.write(excel_row, 0, 'Prepared By', frmt['content_left_format_nb'])
        # ws.write(excel_row, 5, 'Noted By', frmt['content_left_format_nb'])
        #
        # excel_row += 2
        # ws.merge_range(excel_row, 0, excel_row, 2, '', frmt['content_left_format_bb'])
        # ws.merge_range(excel_row, 5, excel_row, 7, '', frmt['content_left_format_bb'])
        # excel_row += 1
        # ws.merge_range(excel_row, 0, excel_row, 2, 'Marketing Clerk-Finance', frmt['content_left_format_nb'])
        # ws.merge_range(excel_row, 5, excel_row, 7, 'Sales & Marketing Supervisor', frmt['content_left_format_nb'])


    def ws_format(self, wb):
        wb = wb

        # Set Font name
        font_name = 'Arial'
        frmt = {}
        # Header Format
        header_format = wb.add_format({
            'align': 'left',
            'bold': True,
        })
        header_format.set_align('left')
        header_format.set_font_name(font_name)
        header_format.set_font_size(11)

        header_format_c = wb.add_format({
            'align': 'center',
            'bold': True,
        })
        header_format_c.set_font_name(font_name)
        header_format_c.set_font_size(11)

        # Sub header format
        sub_header_format = wb.add_format({'bold': True})
        sub_header_format.set_align('left')
        sub_header_format.set_font_name(font_name)
        sub_header_format.set_font_size(10)

        # Other Info sub header format
        other_sub_header_format = wb.add_format()
        other_sub_header_format.set_align('left')
        other_sub_header_format.set_font_name(font_name)
        other_sub_header_format.set_font_size(10)

        # Content Formats
        merged_header_format = wb.add_format({'bold': True})
        content_header_format_yellow = wb.add_format({'bold': True})
        merged_header_format.set_align('center')
        merged_header_format.set_font_name(font_name)
        merged_header_format.set_font_size(10)
        merged_header_format.set_bg_color('#3498db')
        merged_header_format.set_border()

        content_header_format = wb.add_format({'bold': True})
        content_header_format.set_align('center')
        content_header_format.set_align('vcenter')
        content_header_format.set_font_name(font_name)
        content_header_format.set_font_size(10)
        content_header_format.set_font_color('white')
        content_header_format.set_border()
        content_header_format.set_bg_color('#0f3266')
        content_header_format.set_text_wrap()
        # content_header_format_yellow.set_bg_color('yellow')

        content_header_format_lb = wb.add_format({'bold': True})
        content_header_format_lb.set_align('center')
        content_header_format_lb.set_align('vcenter')
        content_header_format_lb.set_font_name(font_name)
        content_header_format_lb.set_font_size(10)
        content_header_format_lb.set_font_color('white')
        content_header_format_lb.set_border()
        content_header_format_lb.set_bg_color('#1e90ff')
        content_header_format_lb.set_text_wrap()


        content_header_number_format = wb.add_format({'bold': True, 'num_format': '#,##0.00_);[Red](#,##0.00);-  ;@'})
        content_header_number_format.set_align('right')
        content_header_number_format.set_align('vcenter')
        content_header_number_format.set_font_name(font_name)
        content_header_number_format.set_font_size(10)
        content_header_number_format.set_font_color('white')
        content_header_number_format.set_border()
        content_header_number_format.set_text_wrap()
        content_header_number_format.set_bg_color('#0f3266')

        content_left_format = wb.add_format()
        content_left_format.set_align('left')
        content_left_format.set_align('vcenter')
        content_left_format.set_font_name(font_name)
        content_left_format.set_font_size(10)
        content_left_format.set_border()

        content_left_format_bb = wb.add_format()
        content_left_format_bb.set_align('left')
        content_left_format_bb.set_align('vcenter')
        content_left_format_bb.set_font_name(font_name)
        content_left_format_bb.set_font_size(10)
        content_left_format_bb.set_bottom()

        content_left_format_red = wb.add_format()
        content_left_format_red.set_align('left')
        content_left_format_red.set_align('vcenter')
        content_left_format_red.set_font_name(font_name)
        content_left_format_red.set_font_size(10)
        content_left_format_red.set_bg_color('red')
        content_left_format_red.set_border()

        content_right_format = wb.add_format(
            {'num_format': '#,##0.00_);[Red](#,##0.00);-  ;@'}
        )
        content_right_format.set_align('right')
        content_right_format.set_font_name(font_name)
        content_right_format.set_align('vcenter')
        content_right_format.set_font_size(10)
        content_right_format.set_border()

        content_right_format_nb = wb.add_format(
            {'num_format': '#,##0.00_);[Red](#,##0.00);-  ;@'}
        )
        content_right_format_nb.set_align('right')
        content_right_format_nb.set_font_name(font_name)
        content_right_format_nb.set_align('vcenter')
        content_right_format_nb.set_font_size(10)


        content_right_format_gray = wb.add_format(
            {'num_format': '#,##0.00_);[Red](#,##0.00);-  ;@'}
        )
        content_right_format_gray.set_align('right')
        content_right_format_gray.set_font_name(font_name)
        content_right_format_gray.set_align('vcenter')
        content_right_format_gray.set_font_size(10)
        content_right_format_gray.set_border()
        content_right_format_gray.set_bg_color('gray')

        content_right_denim_format = wb.add_format(
            {'num_format': '#,##0.00_);[Red](#,##0.00);-  ;@'}
        )
        content_right_denim_format.set_align('right')
        content_right_denim_format.set_font_name(font_name)
        content_right_denim_format.set_font_size(10)
        content_right_denim_format.set_border()
        content_right_denim_format.set_bg_color('#6F8FAF')

        content_center_format = wb.add_format()
        content_center_format.set_align('center')
        content_center_format.set_align('vcenter')
        content_center_format.set_font_name(font_name)
        content_center_format.set_text_wrap()
        content_center_format.set_font_size(10)
        content_center_format.set_border()

        # Footer Format
        footer_format = wb.add_format({'bold': True})
        footer_format.set_align('center')
        footer_format.set_font_name(font_name)
        footer_format.set_font_size(11)
        footer_format.set_bg_color('#4FC3F7')
        footer_format.set_border()

        number_footer_format = wb.add_format(
            {'bold': True, 'num_format': '#,##0.00_);[Red](#,##0.00);-  ;@'}
        )

        time_format = wb.add_format(
            {'num_format': 'hh:mm:ss'}
        )
        time_format.set_align('left')
        time_format.set_font_name(font_name)
        time_format.set_font_size(10)
        time_format.set_border()

        date_format = wb.add_format(
            {'num_format': 'MM/DD/YYYY'}
        )
        date_format.set_align('left')
        date_format.set_font_name(font_name)
        date_format.set_font_size(10)
        date_format.set_border()

        date_center_format = wb.add_format(
            {'num_format': 'MM/DD/YYYY'}
        )
        date_center_format.set_align('center')
        date_center_format.set_align('vcenter')
        date_center_format.set_font_name(font_name)
        date_center_format.set_font_size(10)
        date_center_format.set_border()

        number_footer_format.set_align('right')
        number_footer_format.set_font_name(font_name)
        number_footer_format.set_font_size(10)
        number_footer_format.set_bg_color('#CCFFCC')
        number_footer_format.set_border()

        content_left_format_nb = wb.add_format()
        content_left_format_nb.set_align('left')
        content_left_format_nb.set_align('vcenter')
        content_left_format_nb.set_font_name(font_name)
        content_left_format_nb.set_font_size(10)

        content_right_format_lb = wb.add_format(
            {'num_format': '#,##0.00_);[Red](#,##0.00);-  ;@'}
        )
        content_right_format_lb.set_align('right')
        content_right_format_lb.set_font_name(font_name)
        content_right_format_lb.set_align('vcenter')
        content_right_format_lb.set_font_size(10)
        content_right_format_lb.set_bg_color('#9fb6cd')
        content_right_format_lb.set_border()

        content_right_format_lr = wb.add_format(
            {'num_format': '#,##0.00_);[Red](#,##0.00);-  ;@'}
        )
        content_right_format_lr.set_align('right')
        content_right_format_lr.set_font_name(font_name)
        content_right_format_lr.set_align('vcenter')
        content_right_format_lr.set_font_size(10)
        content_right_format_lr.set_bg_color('#fae29c')
        content_right_format_lr.set_border()

        content_right_format_lg = wb.add_format(
            {'num_format': '#,##0.00_);[Red](#,##0.00);-  ;@'}
        )
        content_right_format_lg.set_align('right')
        content_right_format_lg.set_font_name(font_name)
        content_right_format_lg.set_align('vcenter')
        content_right_format_lg.set_font_size(10)
        content_right_format_lg.set_bg_color('#deb887')
        content_right_format_lg.set_border()

        content_header_bl2_format = wb.add_format({'bold': True})
        content_header_bl2_format.set_align('left')
        content_header_bl2_format.set_align('vcenter')
        content_header_bl2_format.set_font_name(font_name)
        content_header_bl2_format.set_font_size(10)
        content_header_bl2_format.set_font_color('black')
        content_header_bl2_format.set_border()
        content_header_bl2_format.set_bg_color('#a7aed3')

        frmt['number_footer_format'] = number_footer_format
        frmt['date_format'] = date_format
        frmt['footer_format'] = footer_format
        frmt['date_center_format'] = date_center_format
        frmt['content_left_format'] = content_left_format
        frmt['content_right_format'] = content_right_format
        frmt['content_right_denim_format'] = content_right_denim_format
        frmt['content_center_format'] = content_center_format
        # frmt['content_header_format_yellow'] = content_header_format_yellow
        frmt['content_header_format'] = content_header_format
        frmt['content_header_format_lb'] = content_header_format_lb
        frmt['merged_header_format'] = merged_header_format
        frmt['other_sub_header_format'] = other_sub_header_format
        frmt['header_format'] = header_format
        frmt['header_format_c'] = header_format_c
        frmt['sub_header_format'] = sub_header_format
        frmt['number_footer_format'] = number_footer_format
        frmt['time_format'] = time_format
        frmt['content_header_number_format'] = content_header_number_format
        frmt['content_left_format_nb'] = content_left_format_nb
        frmt['content_left_format_red'] = content_left_format_red
        frmt['content_right_format_lb'] = content_right_format_lb
        frmt['content_right_format_lr'] = content_right_format_lr
        frmt['content_right_format_lg'] = content_right_format_lg
        frmt['content_right_format_gray'] = content_right_format_gray
        frmt['content_header_bl2_format'] = content_header_bl2_format
        frmt['content_left_format_bb'] = content_left_format_bb
        frmt['content_right_format_nb'] = content_right_format_nb


        return frmt