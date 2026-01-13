#!/usr/bin/env python3
"""
PDF Report Generator for OPT - OpenPenTest
Generates professional security assessment reports in PDF format
"""

import json
import html
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, Image, KeepTogether
)
from reportlab.pdfgen import canvas


class PDFReportGenerator:
    """Generate professional PDF security reports"""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#6366f1'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))

        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='CustomSubtitle',
            parent=self.styles['Normal'],
            fontSize=14,
            textColor=colors.HexColor('#64748b'),
            spaceAfter=20,
            alignment=TA_CENTER
        ))

        # Section header
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#1e293b'),
            spaceBefore=20,
            spaceAfter=12,
            fontName='Helvetica-Bold'
        ))

        # Severity critical
        self.styles.add(ParagraphStyle(
            name='Critical',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#dc2626'),
            fontName='Helvetica-Bold'
        ))

        # Severity high
        self.styles.add(ParagraphStyle(
            name='High',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#ea580c'),
            fontName='Helvetica-Bold'
        ))

        # Code style - check if already exists
        if 'CustomCode' not in self.styles:
            self.styles.add(ParagraphStyle(
                name='CustomCode',
                parent=self.styles['Normal'],
                fontSize=9,
                fontName='Courier',
                textColor=colors.HexColor('#1e293b'),
                backColor=colors.HexColor('#f1f5f9'),
                leftIndent=10,
                rightIndent=10,
                spaceBefore=6,
                spaceAfter=6
            ))

    def generate_report(self, scan_data: Dict[str, Any], output_path: Optional[Path] = None) -> BytesIO:
        """
        Generate a complete PDF security report

        Args:
            scan_data: Dictionary containing scan results and metadata
            output_path: Optional path to save PDF file

        Returns:
            BytesIO object containing the PDF
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=1*inch,
            bottomMargin=0.75*inch
        )

        # Build the document content
        story = []

        # Cover page
        story.extend(self._build_cover_page(scan_data))
        story.append(PageBreak())

        # Executive summary
        story.extend(self._build_executive_summary(scan_data))
        story.append(PageBreak())

        # Vulnerability details
        story.extend(self._build_vulnerability_details(scan_data))

        # Recommendations
        if scan_data.get('vulnerabilities'):
            story.append(PageBreak())
            story.extend(self._build_recommendations(scan_data))

        # Build PDF
        doc.build(story)
        buffer.seek(0)

        # Save to file if path provided
        if output_path:
            with open(output_path, 'wb') as f:
                f.write(buffer.getvalue())
            buffer.seek(0)

        return buffer

    def _build_cover_page(self, scan_data: Dict[str, Any]) -> List:
        """Build the cover page"""
        story = []

        # Title
        story.append(Spacer(1, 2*inch))
        story.append(Paragraph("OPT - OpenPenTest", self.styles['CustomTitle']))
        story.append(Paragraph("Web Security Assessment Report", self.styles['CustomSubtitle']))

        # Report info
        story.append(Spacer(1, 1*inch))

        info_data = [
            ['Target:', scan_data.get('target', 'N/A')],
            ['Scan ID:', scan_data.get('scan_id', 'N/A')],
            ['Date:', datetime.fromisoformat(scan_data.get('created_at', datetime.now().isoformat())).strftime('%Y-%m-%d %H:%M:%S')],
            ['Status:', scan_data.get('status', 'N/A').upper()],
        ]

        info_table = Table(info_data, colWidths=[2*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#475569')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ]))

        story.append(info_table)

        # Disclaimer
        story.append(Spacer(1, 2*inch))
        disclaimer_text = (
            "This report contains confidential information about security vulnerabilities "
            "discovered during automated security testing. Distribution of this report should "
            "be limited to authorized personnel only."
        )
        story.append(Paragraph(disclaimer_text, self.styles['Normal']))

        return story

    def _build_executive_summary(self, scan_data: Dict[str, Any]) -> List:
        """Build executive summary section"""
        story = []

        story.append(Paragraph("Executive Summary", self.styles['SectionHeader']))
        story.append(Spacer(1, 0.2*inch))

        # Get vulnerability counts
        vulnerabilities = scan_data.get('vulnerabilities', [])
        total_vulns = len(vulnerabilities)

        severity_counts = {
            'critical': 0,
            'high': 0,
            'medium': 0,
            'low': 0,
            'info': 0
        }

        for vuln in vulnerabilities:
            severity = vuln.get('severity', 'info').lower()
            if severity in severity_counts:
                severity_counts[severity] += 1

        # Calculate risk score
        risk_score = min(100, (
            severity_counts['critical'] * 10 +
            severity_counts['high'] * 7 +
            severity_counts['medium'] * 4 +
            severity_counts['low'] * 1
        ))

        # Determine risk level
        if risk_score >= 70:
            risk_level = "CRITICAL"
            risk_color = colors.HexColor('#dc2626')
        elif risk_score >= 40:
            risk_level = "HIGH"
            risk_color = colors.HexColor('#ea580c')
        elif risk_score >= 20:
            risk_level = "MEDIUM"
            risk_color = colors.HexColor('#f59e0b')
        elif risk_score > 0:
            risk_level = "LOW"
            risk_color = colors.HexColor('#84cc16')
        else:
            risk_level = "SAFE"
            risk_color = colors.HexColor('#22c55e')

        # Summary text
        summary_text = (
            f"This security assessment identified <b>{total_vulns}</b> potential security issues "
            f"in the target application. The overall risk score is <b>{risk_score}/100</b>, "
            f"indicating a <b>{risk_level}</b> risk level."
        )
        story.append(Paragraph(summary_text, self.styles['Normal']))
        story.append(Spacer(1, 0.3*inch))

        # Vulnerability breakdown table
        vuln_data = [
            ['Severity', 'Count', 'Percentage'],
            ['Critical', str(severity_counts['critical']), f"{(severity_counts['critical']/max(total_vulns, 1)*100):.1f}%"],
            ['High', str(severity_counts['high']), f"{(severity_counts['high']/max(total_vulns, 1)*100):.1f}%"],
            ['Medium', str(severity_counts['medium']), f"{(severity_counts['medium']/max(total_vulns, 1)*100):.1f}%"],
            ['Low', str(severity_counts['low']), f"{(severity_counts['low']/max(total_vulns, 1)*100):.1f}%"],
            ['Info', str(severity_counts['info']), f"{(severity_counts['info']/max(total_vulns, 1)*100):.1f}%"],
        ]

        vuln_table = Table(vuln_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
        vuln_table.setStyle(TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

            # Data rows
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),

            # Severity colors
            ('TEXTCOLOR', (0, 1), (0, 1), colors.HexColor('#dc2626')),  # Critical
            ('TEXTCOLOR', (0, 2), (0, 2), colors.HexColor('#ea580c')),  # High
            ('TEXTCOLOR', (0, 3), (0, 3), colors.HexColor('#f59e0b')),  # Medium
            ('TEXTCOLOR', (0, 4), (0, 4), colors.HexColor('#84cc16')),  # Low
            ('TEXTCOLOR', (0, 5), (0, 5), colors.HexColor('#3b82f6')),  # Info
        ]))

        story.append(vuln_table)

        return story

    def _build_vulnerability_details(self, scan_data: Dict[str, Any]) -> List:
        """Build detailed vulnerability findings section"""
        story = []

        story.append(Paragraph("Vulnerability Findings", self.styles['SectionHeader']))
        story.append(Spacer(1, 0.2*inch))

        vulnerabilities = scan_data.get('vulnerabilities', [])

        if not vulnerabilities:
            story.append(Paragraph(
                "No vulnerabilities were identified during this security assessment.",
                self.styles['Normal']
            ))
            return story

        # Sort by severity
        severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3, 'info': 4}
        sorted_vulns = sorted(
            vulnerabilities,
            key=lambda x: severity_order.get(x.get('severity', 'info').lower(), 5)
        )

        for idx, vuln in enumerate(sorted_vulns, 1):
            # Keep vulnerability together on same page
            vuln_items = []

            # Vulnerability header
            severity = vuln.get('severity', 'info').upper()
            title = vuln.get('name', 'Unknown Vulnerability')

            header_text = f"<b>{idx}. [{severity}] {title}</b>"
            vuln_items.append(Paragraph(header_text, self.styles['Heading3']))
            vuln_items.append(Spacer(1, 0.1*inch))

            # Vulnerability details table
            details_data = []

            if vuln.get('description'):
                details_data.append(['Description:', vuln['description']])

            if vuln.get('url'):
                details_data.append(['Affected URL:', vuln['url']])

            if vuln.get('tool') or vuln.get('source'):
                tool = vuln.get('tool') or vuln.get('source', 'N/A')
                details_data.append(['Detection Tool:', tool])

            if vuln.get('cvss_score'):
                details_data.append(['CVSS Score:', str(vuln['cvss_score'])])

            if vuln.get('cve_id') or vuln.get('cwe_id'):
                cve_cwe = vuln.get('cve_id') or vuln.get('cwe_id', 'N/A')
                details_data.append(['CVE/CWE:', cve_cwe])

            if details_data:
                details_table = Table(details_data, colWidths=[1.5*inch, 5*inch])
                details_table.setStyle(TableStyle([
                    ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                    ('TOPPADDING', (0, 0), (-1, -1), 6),
                    ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#475569')),
                ]))
                vuln_items.append(details_table)

            # Add recommendation if available
            if vuln.get('recommendation'):
                vuln_items.append(Spacer(1, 0.1*inch))
                vuln_items.append(Paragraph("<b>Recommendation:</b>", self.styles['Normal']))
                vuln_items.append(Paragraph(vuln['recommendation'], self.styles['Normal']))

            # Add testing command if available
            if vuln.get('testing_command'):
                vuln_items.append(Spacer(1, 0.1*inch))
                vuln_items.append(Paragraph("<b>Testing Command:</b>", self.styles['Normal']))
                # Escape HTML characters to avoid XML parsing issues
                escaped_command = html.escape(vuln['testing_command'])
                vuln_items.append(Paragraph(f"<font name='Courier' size='8'>{escaped_command}</font>", self.styles['CustomCode']))

            vuln_items.append(Spacer(1, 0.2*inch))

            # Keep vulnerability together
            story.append(KeepTogether(vuln_items))

        return story

    def _build_recommendations(self, scan_data: Dict[str, Any]) -> List:
        """Build recommendations section"""
        story = []

        story.append(Paragraph("Remediation Roadmap", self.styles['SectionHeader']))
        story.append(Spacer(1, 0.2*inch))

        roadmap_text = (
            "Based on the identified vulnerabilities, we recommend the following prioritized remediation approach:"
        )
        story.append(Paragraph(roadmap_text, self.styles['Normal']))
        story.append(Spacer(1, 0.15*inch))

        # Priority recommendations
        recommendations = [
            {
                'priority': 'Immediate (Critical)',
                'action': 'Address all CRITICAL severity vulnerabilities within 24-48 hours',
                'details': 'These vulnerabilities pose an immediate risk and could lead to complete system compromise.'
            },
            {
                'priority': 'High Priority',
                'action': 'Remediate HIGH severity issues within 1 week',
                'details': 'These issues represent significant security risks that should be addressed promptly.'
            },
            {
                'priority': 'Medium Priority',
                'action': 'Fix MEDIUM severity vulnerabilities within 2-4 weeks',
                'details': 'While not immediately critical, these issues should be addressed in the next sprint cycle.'
            },
            {
                'priority': 'Low Priority',
                'action': 'Address LOW and INFO findings during regular maintenance',
                'details': 'These represent best practice improvements and minor security enhancements.'
            },
        ]

        for rec in recommendations:
            story.append(Paragraph(f"<b>{rec['priority']}</b>", self.styles['Heading4']))
            story.append(Paragraph(f"• {rec['action']}", self.styles['Normal']))
            story.append(Paragraph(f"<i>{rec['details']}</i>", self.styles['Normal']))
            story.append(Spacer(1, 0.1*inch))

        # General recommendations
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph("General Security Best Practices", self.styles['Heading4']))

        general_recs = [
            "Implement a Web Application Firewall (WAF) to provide an additional layer of security",
            "Establish a regular security testing schedule (quarterly recommended)",
            "Implement security headers (CSP, HSTS, X-Frame-Options, etc.)",
            "Keep all software components and dependencies up to date",
            "Implement proper input validation and output encoding throughout the application",
            "Use parameterized queries to prevent SQL injection attacks",
            "Implement rate limiting to prevent brute force attacks",
            "Enable comprehensive logging and monitoring for security events",
        ]

        for rec in general_recs:
            story.append(Paragraph(f"• {rec}", self.styles['Normal']))

        return story


def generate_pdf_report(scan_data: Dict[str, Any], output_path: Optional[Path] = None) -> BytesIO:
    """
    Convenience function to generate a PDF report

    Args:
        scan_data: Dictionary containing scan results
        output_path: Optional file path to save PDF

    Returns:
        BytesIO object containing the PDF
    """
    generator = PDFReportGenerator()
    return generator.generate_report(scan_data, output_path)


def generate_consolidated_pdf_report(report_data: Dict[str, Any]) -> BytesIO:
    """
    Generate a clean, professional consolidated PDF report
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        leftMargin=0.75*inch,
        rightMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )
    story = []
    styles = getSampleStyleSheet()
    
    # Colors
    PRIMARY = colors.HexColor('#6366f1')
    DARK = colors.HexColor('#1e293b')
    GRAY = colors.HexColor('#64748b')
    LIGHT_GRAY = colors.HexColor('#f1f5f9')
    BORDER = colors.HexColor('#e2e8f0')
    
    SEVERITY = {
        'critical': colors.HexColor('#dc2626'),
        'high': colors.HexColor('#ea580c'),
        'medium': colors.HexColor('#f59e0b'),
        'low': colors.HexColor('#22c55e'),
        'info': colors.HexColor('#3b82f6'),
    }

    # =========================================================================
    # PAGE 1: COVER & SUMMARY
    # =========================================================================
    
    # Title
    title_style = ParagraphStyle(
        name='Title',
        fontSize=26,
        textColor=PRIMARY,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        name='Subtitle',
        fontSize=13,
        textColor=GRAY,
        alignment=TA_CENTER,
        fontName='Helvetica',
        spaceAfter=25
    )
    
    story.append(Spacer(1, 0.4*inch))
    story.append(Paragraph("OPT - OpenPenTest", title_style))
    story.append(Spacer(1, 0.1*inch))
    story.append(Paragraph("Consolidated Security Report", subtitle_style))
    
    # Divider
    divider = Table([['']], colWidths=[6.5*inch], rowHeights=[2])
    divider.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), PRIMARY)]))
    story.append(divider)
    story.append(Spacer(1, 0.3*inch))
    
    # Report Info
    time_range_text = {
        '7d': 'Last 7 Days',
        '30d': 'Last 30 Days', 
        '90d': 'Last 90 Days',
        'all': 'All Time'
    }.get(report_data.get('time_range', 'all'), 'All Time')
    
    info_style = ParagraphStyle(name='Info', fontSize=11, textColor=DARK, fontName='Helvetica')
    info_bold = ParagraphStyle(name='InfoBold', fontSize=11, textColor=DARK, fontName='Helvetica-Bold')
    
    info_data = [
        [Paragraph("Report Period:", info_bold), Paragraph(time_range_text, info_style)],
        [Paragraph("Generated:", info_bold), Paragraph(datetime.now().strftime('%B %d, %Y at %H:%M'), info_style)],
        [Paragraph("Requested By:", info_bold), Paragraph(report_data.get('requested_by', 'System'), info_style)],
    ]
    
    info_table = Table(info_data, colWidths=[1.5*inch, 5*inch])
    info_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.35*inch))
    
    # =========================================================================
    # SUMMARY METRICS
    # =========================================================================
    
    section_style = ParagraphStyle(
        name='Section',
        fontSize=14,
        textColor=DARK,
        fontName='Helvetica-Bold',
        spaceBefore=10,
        spaceAfter=10
    )
    
    story.append(Paragraph("Summary", section_style))
    
    total_scans = report_data.get('total_scans', 0)
    total_vulns = report_data.get('total_vulnerabilities', 0)
    critical = report_data.get('critical_count', 0)
    high = report_data.get('high_count', 0)
    medium = report_data.get('medium_count', 0)
    low = report_data.get('low_count', 0)
    info = report_data.get('info_count', 0)
    
    summary_data = [
        ['Metric', 'Value'],
        ['Total Scans Completed', str(total_scans)],
        ['Total Vulnerabilities Found', str(total_vulns)],
        ['Critical Severity', str(critical)],
        ['High Severity', str(high)],
        ['Medium Severity', str(medium)],
        ['Low Severity', str(low)],
        ['Informational', str(info)],
    ]
    
    summary_table = Table(summary_data, colWidths=[4*inch, 2.5*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 1, BORDER),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        # Color severity rows
        ('TEXTCOLOR', (1, 3), (1, 3), SEVERITY['critical']),
        ('FONTNAME', (1, 3), (1, 3), 'Helvetica-Bold'),
        ('TEXTCOLOR', (1, 4), (1, 4), SEVERITY['high']),
        ('FONTNAME', (1, 4), (1, 4), 'Helvetica-Bold'),
        ('TEXTCOLOR', (1, 5), (1, 5), SEVERITY['medium']),
        ('TEXTCOLOR', (1, 6), (1, 6), SEVERITY['low']),
        ('TEXTCOLOR', (1, 7), (1, 7), SEVERITY['info']),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 0.3*inch))
    
    # =========================================================================
    # SEVERITY DISTRIBUTION
    # =========================================================================
    
    story.append(Paragraph("Severity Distribution", section_style))
    
    if total_vulns > 0:
        dist_data = [
            ['Severity', 'Count', 'Percentage'],
            ['Critical', str(critical), f"{(critical/total_vulns*100):.1f}%"],
            ['High', str(high), f"{(high/total_vulns*100):.1f}%"],
            ['Medium', str(medium), f"{(medium/total_vulns*100):.1f}%"],
            ['Low', str(low), f"{(low/total_vulns*100):.1f}%"],
            ['Info', str(info), f"{(info/total_vulns*100):.1f}%"],
        ]
    else:
        dist_data = [
            ['Severity', 'Count', 'Percentage'],
            ['Critical', '0', '0%'],
            ['High', '0', '0%'],
            ['Medium', '0', '0%'],
            ['Low', '0', '0%'],
            ['Info', '0', '0%'],
        ]
    
    dist_table = Table(dist_data, colWidths=[2.5*inch, 2*inch, 2*inch])
    dist_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 1, BORDER),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        # Color code severity names
        ('TEXTCOLOR', (0, 1), (0, 1), SEVERITY['critical']),
        ('FONTNAME', (0, 1), (0, 1), 'Helvetica-Bold'),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#fef2f2')),
        ('TEXTCOLOR', (0, 2), (0, 2), SEVERITY['high']),
        ('FONTNAME', (0, 2), (0, 2), 'Helvetica-Bold'),
        ('BACKGROUND', (0, 2), (-1, 2), colors.HexColor('#fff7ed')),
        ('TEXTCOLOR', (0, 3), (0, 3), SEVERITY['medium']),
        ('FONTNAME', (0, 3), (0, 3), 'Helvetica-Bold'),
        ('BACKGROUND', (0, 3), (-1, 3), colors.HexColor('#fefce8')),
        ('TEXTCOLOR', (0, 4), (0, 4), SEVERITY['low']),
        ('FONTNAME', (0, 4), (0, 4), 'Helvetica-Bold'),
        ('BACKGROUND', (0, 4), (-1, 4), colors.HexColor('#f0fdf4')),
        ('TEXTCOLOR', (0, 5), (0, 5), SEVERITY['info']),
        ('FONTNAME', (0, 5), (0, 5), 'Helvetica-Bold'),
        ('BACKGROUND', (0, 5), (-1, 5), colors.HexColor('#eff6ff')),
    ]))
    story.append(dist_table)
    
    # Page break
    story.append(PageBreak())
    
    # =========================================================================
    # TOP TARGETS
    # =========================================================================
    
    if report_data.get('top_targets') and len(report_data.get('top_targets', [])) > 0:
        story.append(Paragraph("Top Scanned Targets", section_style))
        
        target_data = [['#', 'Domain', 'Scans', 'Critical', 'High', 'Medium', 'Low', 'Total']]
        
        for idx, target in enumerate(report_data.get('top_targets', [])[:10], 1):
            domain = target.get('domain', 'Unknown')
            if len(domain) > 35:
                domain = domain[:32] + '...'
            
            target_data.append([
                str(idx),
                domain,
                str(target.get('count', 0)),
                str(target.get('critical', 0)),
                str(target.get('high', 0)),
                str(target.get('medium', 0)),
                str(target.get('low', 0)),
                str(target.get('vulnerabilities', 0))
            ])

        target_table = Table(target_data, colWidths=[0.4*inch, 2.4*inch, 0.6*inch, 0.7*inch, 0.7*inch, 0.7*inch, 0.6*inch, 0.7*inch])
        target_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (1, 1), (1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 1, BORDER),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            # Color severity columns
            ('TEXTCOLOR', (3, 1), (3, -1), SEVERITY['critical']),
            ('TEXTCOLOR', (4, 1), (4, -1), SEVERITY['high']),
            ('TEXTCOLOR', (5, 1), (5, -1), SEVERITY['medium']),
            ('TEXTCOLOR', (6, 1), (6, -1), SEVERITY['low']),
        ]))
        story.append(target_table)
        story.append(Spacer(1, 0.4*inch))
    
    # =========================================================================
    # KEY STATISTICS BOX
    # =========================================================================
    
    story.append(Paragraph("Key Statistics", section_style))
    
    # Calculate additional stats
    avg_vulns = round(total_vulns / max(total_scans, 1), 1)
    high_risk_scans = len([t for t in report_data.get('top_targets', []) if t.get('critical', 0) > 0 or t.get('high', 0) > 0])
    
    stats_data = [
        ['Statistic', 'Value', 'Statistic', 'Value'],
        ['Average Vulnerabilities/Scan', str(avg_vulns), 'Targets with High/Critical', str(high_risk_scans)],
        ['Most Common Severity', 
         'Critical' if critical >= max(high, medium, low, info, 1) else 
         'High' if high >= max(medium, low, info, 1) else
         'Medium' if medium >= max(low, info, 1) else
         'Low' if low >= max(info, 1) else 'Info',
         'Total Unique Targets', str(len(report_data.get('top_targets', [])))],
    ]
    
    stats_table = Table(stats_data, colWidths=[2.2*inch, 1.1*inch, 2.2*inch, 1.1*inch])
    stats_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('ALIGN', (3, 0), (3, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 1, BORDER),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('FONTNAME', (1, 1), (1, -1), 'Helvetica-Bold'),
        ('FONTNAME', (3, 1), (3, -1), 'Helvetica-Bold'),
    ]))
    story.append(stats_table)
    story.append(Spacer(1, 0.4*inch))
    
    # =========================================================================
    # RECOMMENDATIONS
    # =========================================================================
    
    story.append(Paragraph("Recommendations", section_style))
    
    rec_style = ParagraphStyle(
        name='Recommendation',
        fontSize=10,
        textColor=DARK,
        fontName='Helvetica',
        leftIndent=20,
        spaceAfter=8,
        leading=14
    )
    
    recommendations = []
    
    if critical > 0:
        recommendations.append(f"<b>URGENT:</b> Address {critical} critical vulnerabilities immediately. These represent the highest security risk.")
    
    if high > 0:
        recommendations.append(f"<b>HIGH PRIORITY:</b> Remediate {high} high-severity vulnerabilities within 7 days.")
    
    if medium > 0:
        recommendations.append(f"<b>MEDIUM PRIORITY:</b> Plan remediation for {medium} medium-severity issues within 30 days.")
    
    recommendations.append("<b>BEST PRACTICE:</b> Establish a regular vulnerability scanning schedule (weekly recommended).")
    recommendations.append("<b>BEST PRACTICE:</b> Implement a vulnerability management program with defined SLAs.")
    recommendations.append("<b>BEST PRACTICE:</b> Conduct security awareness training for development teams.")
    
    for i, rec in enumerate(recommendations, 1):
        story.append(Paragraph(f"{i}. {rec}", rec_style))
    
    story.append(Spacer(1, 0.5*inch))
    
    # =========================================================================
    # FOOTER
    # =========================================================================
    
    footer_divider = Table([['']], colWidths=[6.5*inch], rowHeights=[1])
    footer_divider.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), BORDER)]))
    story.append(footer_divider)
    story.append(Spacer(1, 0.2*inch))
    
    footer_style = ParagraphStyle(
        name='Footer',
        fontSize=8,
        textColor=GRAY,
        alignment=TA_CENTER
    )
    story.append(Paragraph(
        f"Generated by OPT - OpenPenTest | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Confidential",
        footer_style
    ))

    # Build PDF
    doc.build(story)
    buffer.seek(0)
    return buffer
