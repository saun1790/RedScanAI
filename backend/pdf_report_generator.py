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
    Generate a consolidated PDF report with summary statistics from multiple scans

    Args:
        report_data: Dictionary containing:
            - total_scans: Number of completed scans
            - total_vulnerabilities: Total vulnerabilities across all scans
            - critical_count: Total critical vulnerabilities
            - high_count: Total high vulnerabilities
            - medium_count: Total medium vulnerabilities
            - low_count: Total low vulnerabilities
            - info_count: Total info vulnerabilities
            - top_targets: List of top scanned targets with stats
            - time_range: Time range filter (7d, 30d, 90d, all)

    Returns:
        BytesIO object containing the PDF
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    story = []

    # Setup styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        name='Title',
        fontSize=24,
        textColor=colors.HexColor('#6366f1'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    heading_style = ParagraphStyle(
        name='Heading',
        fontSize=16,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=12,
        spaceBefore=20,
        fontName='Helvetica-Bold'
    )

    # Title
    story.append(Paragraph("OPT - OpenPenTest", title_style))
    story.append(Paragraph("Consolidated Security Report", styles['Heading2']))
    story.append(Spacer(1, 0.3*inch))

    # Report metadata
    time_range_text = {
        '7d': 'Last 7 Days',
        '30d': 'Last 30 Days',
        '90d': 'Last 90 Days',
        'all': 'All Time'
    }.get(report_data.get('time_range', 'all'), 'All Time')

    metadata = [
        ['Report Period:', time_range_text],
        ['Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
        ['Total Scans:', str(report_data.get('total_scans', 0))],
    ]
    t = Table(metadata, colWidths=[2*inch, 4*inch])
    t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#64748b')),
        ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#1e293b')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.4*inch))

    # Executive Summary
    total_vulns = report_data.get('total_vulnerabilities', 0)
    total_scans = report_data.get('total_scans', 0)
    avg_per_scan = (total_vulns / total_scans) if total_scans > 0 else 0

    summary_data = [
        ['Metric', 'Value'],
        ['Total Scans Analyzed', str(total_scans)],
        ['Total Vulnerabilities Found', str(total_vulns)],
        ['Average per Scan', f'{avg_per_scan:.1f}'],
        ['Critical Issues', str(report_data.get('critical_count', 0))],
        ['High Severity Issues', str(report_data.get('high_count', 0))],
    ]

    t = Table(summary_data, colWidths=[3*inch, 3*inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))

    # Keep title and table together
    story.append(KeepTogether([
        Paragraph("Executive Summary", heading_style),
        t
    ]))
    story.append(Spacer(1, 0.4*inch))

    # Severity Distribution
    severity_data = [
        ['Severity', 'Count', 'Percentage'],
        ['Critical', str(report_data.get('critical_count', 0)),
         f"{(report_data.get('critical_count', 0)/max(total_vulns, 1)*100):.1f}%"],
        ['High', str(report_data.get('high_count', 0)),
         f"{(report_data.get('high_count', 0)/max(total_vulns, 1)*100):.1f}%"],
        ['Medium', str(report_data.get('medium_count', 0)),
         f"{(report_data.get('medium_count', 0)/max(total_vulns, 1)*100):.1f}%"],
        ['Low', str(report_data.get('low_count', 0)),
         f"{(report_data.get('low_count', 0)/max(total_vulns, 1)*100):.1f}%"],
        ['Info', str(report_data.get('info_count', 0)),
         f"{(report_data.get('info_count', 0)/max(total_vulns, 1)*100):.1f}%"],
    ]

    t = Table(severity_data, colWidths=[2*inch, 2*inch, 2*inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        # Color code rows by severity
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#fee2e2')),  # Critical
        ('BACKGROUND', (0, 2), (-1, 2), colors.HexColor('#fed7aa')),  # High
        ('BACKGROUND', (0, 3), (-1, 3), colors.HexColor('#fef3c7')),  # Medium
        ('BACKGROUND', (0, 4), (-1, 4), colors.HexColor('#d9f99d')),  # Low
        ('BACKGROUND', (0, 5), (-1, 5), colors.HexColor('#dbeafe')),  # Info
    ]))

    # Keep title and table together
    story.append(KeepTogether([
        Paragraph("Severity Distribution", heading_style),
        t
    ]))
    story.append(Spacer(1, 0.4*inch))

    # Vulnerability Trends
    if report_data.get('trend_data') and len(report_data.get('trend_data', [])) > 0:
        trend_data_list = report_data.get('trend_data', [])
        trend_table_data = [['Scan', 'Critical', 'High', 'Medium', 'Low', 'Total']]
        for trend in trend_data_list:
            trend_table_data.append([
                trend.get('name', 'N/A'),
                str(trend.get('critical', 0)),
                str(trend.get('high', 0)),
                str(trend.get('medium', 0)),
                str(trend.get('low', 0)),
                str(trend.get('total', 0))
            ])

        t = Table(trend_table_data, colWidths=[1.2*inch, 0.9*inch, 0.9*inch, 0.9*inch, 0.9*inch, 1*inch])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ]))

        story.append(KeepTogether([
            Paragraph("Vulnerability Trends (Last 10 Scans)", heading_style),
            t
        ]))
        story.append(Spacer(1, 0.4*inch))

    # Top Targets
    if report_data.get('top_targets'):
        target_data = [['Rank', 'Target', 'Scans', 'Total', 'C', 'H', 'M', 'L', 'I']]
        for idx, target in enumerate(report_data.get('top_targets', [])[:5], 1):
            target_data.append([
                str(idx),
                target['domain'],
                str(target['count']),
                str(target['vulnerabilities']),
                str(target.get('critical', 0)),
                str(target.get('high', 0)),
                str(target.get('medium', 0)),
                str(target.get('low', 0)),
                str(target.get('info', 0))
            ])

        t = Table(target_data, colWidths=[0.4*inch, 2*inch, 0.7*inch, 0.7*inch, 0.5*inch, 0.5*inch, 0.5*inch, 0.5*inch, 0.5*inch])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ]))

        story.append(KeepTogether([
            Paragraph("Top Scanned Targets", heading_style),
            t,
            Spacer(1, 0.1*inch),
            Paragraph("Legend: C=Critical, H=High, M=Medium, L=Low, I=Info", styles['Normal'])
        ]))
        story.append(Spacer(1, 0.4*inch))

    # Recommendations
    story.append(Paragraph("Key Recommendations", heading_style))
    recommendations = []

    critical_count = report_data.get('critical_count', 0)
    high_count = report_data.get('high_count', 0)

    if critical_count > 0:
        recommendations.append(f"• URGENT: Address {critical_count} critical vulnerabilities immediately")
    if high_count > 0:
        recommendations.append(f"• HIGH PRIORITY: Remediate {high_count} high-severity issues within 7 days")

    if total_scans > 0 and avg_per_scan > 10:
        recommendations.append("• Consider implementing automated security controls to reduce vulnerability count")

    recommendations.append("• Establish a regular scanning schedule (weekly recommended)")
    recommendations.append("• Implement a vulnerability management program")
    recommendations.append("• Conduct security awareness training for development teams")

    for rec in recommendations:
        story.append(Paragraph(rec, styles['Normal']))
        story.append(Spacer(1, 0.1*inch))

    # Build PDF
    doc.build(story)
    buffer.seek(0)
    return buffer
