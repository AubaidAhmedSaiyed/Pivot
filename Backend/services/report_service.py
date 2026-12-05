from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Preformatted,
)


def _safe(value) -> str:
    return escape(str(value if value is not None else ""))


def _styled_table(rows, col_widths, header_bg="#1e293b", stripe=True):
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_bg)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTSIZE", (0, 1), (-1, -1), 8.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]
    if stripe and len(rows) > 2:
        for idx in range(2, len(rows), 2):
            style_cmds.append(
                ("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#f8fafc"))
            )
    table.setStyle(TableStyle(style_cmds))
    return table


def generate_migration_report(migration_run) -> bytes:
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=4,
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["BodyText"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )

    heading_style = ParagraphStyle(
        "ReportHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=6,
    )

    body_style = styles["BodyText"]
    cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["BodyText"],
        fontSize=8.5,
        leading=11,
    )

    story = []

    # Title
    story.append(Paragraph("Pivot Migration Audit Report", title_style))
    story.append(
        Paragraph(
            "MySQL to PostgreSQL Schema Analysis, ML Complexity Prediction & Readiness Summary",
            subtitle_style,
        )
    )

    # Migration information
    story.append(Paragraph("1. Migration Information", heading_style))
    migration_info = [
        ["Field", "Value"],
        ["Migration ID", str(migration_run.id)],
        ["Project ID", str(migration_run.project_id)],
        ["Status", str(migration_run.status)],
        ["Created At", str(migration_run.created_at)],
    ]
    story.append(_styled_table(migration_info, [48 * mm, 126 * mm]))

    # Analysis summary
    analysis = migration_run.analysis_result or {}
    summary = analysis.get("summary", {})
    risk = analysis.get("risk", {})
    ml_prediction = migration_run.ml_prediction or {}
    migration_result = migration_run.migration_result or {}
    readiness = migration_result.get("readiness") or {}

    story.append(Paragraph("2. Schema Analysis Summary", heading_style))
    summary_data = [
        ["Metric", "Count"],
        ["Tables", str(summary.get("table_count", 0))],
        ["Columns", str(summary.get("column_count", 0))],
        ["Primary Keys", str(summary.get("primary_key_count", 0))],
        ["Foreign Keys", str(summary.get("foreign_key_count", 0))],
        ["Constraints", str(summary.get("constraint_count", 0))],
        ["Indexes", str(summary.get("index_count", 0))],
        ["Triggers", str(summary.get("trigger_count", 0))],
        ["Unsupported Features", str(summary.get("unsupported_feature_count", 0))],
    ]
    story.append(_styled_table(summary_data, [104 * mm, 70 * mm]))

    # ML Prediction, Risk & Readiness Summary
    story.append(Paragraph("3. ML Prediction, Risk & Readiness Summary", heading_style))

    confidence_val = ml_prediction.get("confidence")
    confidence_str = (
        f"{round(float(confidence_val) * 100, 1)}%"
        if confidence_val is not None
        else "N/A"
    )
    success_val = ml_prediction.get("success_probability")
    success_str = (
        f"{round(float(success_val) * 100, 1)}%"
        if success_val is not None
        else "N/A"
    )
    effort_min = ml_prediction.get("estimated_effort_minutes")
    effort_hrs = ml_prediction.get("estimated_effort_hours")
    effort_str = (
        f"{effort_min} min ({effort_hrs if effort_hrs is not None else round(float(effort_min) / 60.0, 2)} hrs)"
        if effort_min is not None
        else "N/A"
    )

    probs = ml_prediction.get("probabilities") or {}
    prob_str = (
        " | ".join(
            f"{tier}: {round(float(probs[tier]) * 100, 1)}%"
            for tier in ("LOW", "MEDIUM", "HIGH")
            if tier in probs
        )
        or "N/A"
    )

    prediction_rows = [
        ["Assessment Dimension", "Result"],
        ["ML Predicted Complexity", str(ml_prediction.get("complexity", "UNKNOWN"))],
        ["ML Risk Level", str(ml_prediction.get("risk_level", "UNKNOWN"))],
        ["Model Confidence", confidence_str],
        ["Class Probabilities", prob_str],
        ["Estimated Effort", effort_str],
        ["Estimated Success Probability", success_str],
        ["Rule-Based Risk Level", str(risk.get("risk_level", "UNKNOWN"))],
        ["Readiness Grade", str(readiness.get("readiness_grade", "N/A"))],
        [
            "Compatibility / Automation",
            f"{readiness.get('compatibility_score', 0)}% compatible | "
            f"{readiness.get('automation_rate', 0)}% automated",
        ],
    ]
    story.append(_styled_table(prediction_rows, [64 * mm, 110 * mm]))

    # Rule-based risk findings
    risk_findings = risk.get("findings") or risk.get("reasons") or []
    if risk_findings:
        story.append(Paragraph("4. Rule-Based Risk Findings", heading_style))
        for finding in risk_findings:
            if isinstance(finding, dict):
                label = finding.get("message") or finding.get("reason") or finding.get("rule") or str(finding)
                severity = finding.get("severity") or finding.get("level")
                prefix = f"[{severity}] " if severity else ""
                story.append(Paragraph(f"• {_safe(prefix + str(label))}", body_style))
            else:
                story.append(Paragraph(f"• {_safe(finding)}", body_style))

    # Transformations
    story.append(Paragraph("5. Migration Transformations", heading_style))
    transformations = migration_result.get("transformations", [])

    if transformations:
        transformation_data = [
            ["Type", "Table", "Column", "Target / Action"]
        ]
        for transformation in transformations:
            transformation_data.append(
                [
                    Paragraph(_safe(transformation.get("type", "")), cell_style),
                    Paragraph(_safe(transformation.get("table", "")), cell_style),
                    Paragraph(_safe(transformation.get("column", "")), cell_style),
                    Paragraph(
                        _safe(
                            transformation.get("target")
                            or transformation.get("action")
                            or ""
                        ),
                        cell_style,
                    ),
                ]
            )
        story.append(
            _styled_table(
                transformation_data,
                [36 * mm, 36 * mm, 42 * mm, 60 * mm],
            )
        )
    else:
        story.append(Paragraph("No transformation records available.", body_style))

    # Warnings
    story.append(Paragraph("6. Migration Warnings", heading_style))
    warnings = migration_result.get("warnings", [])
    if warnings:
        for warning in warnings:
            story.append(Paragraph(f"• {_safe(warning)}", body_style))
    else:
        story.append(Paragraph("No migration warnings reported.", body_style))

    # AI Review
    story.append(Paragraph("7. AI Migration Review", heading_style))
    ai_review = migration_run.ai_review or {}
    review_mode = ai_review.get("mode")
    if review_mode:
        story.append(Paragraph(f"<b>Review Mode:</b> {_safe(review_mode)}", body_style))
    story.append(
        Paragraph(_safe(ai_review.get("summary", "No AI review available.")), body_style)
    )

    recommendations = ai_review.get("recommendations", [])
    if recommendations:
        story.append(Spacer(1, 5))
        story.append(Paragraph("<b>Recommendations</b>", body_style))
        for recommendation in recommendations:
            story.append(Paragraph(f"• {_safe(recommendation)}", body_style))

    potential_issues = ai_review.get("potential_issues", [])
    if potential_issues:
        story.append(Spacer(1, 5))
        story.append(Paragraph("<b>Potential Issues</b>", body_style))
        for issue in potential_issues:
            story.append(Paragraph(f"• {_safe(issue)}", body_style))

    # Generated SQL
    story.append(Paragraph("8. Generated PostgreSQL DDL", heading_style))
    generated_sql = migration_result.get(
        "sql",
        "-- No generated SQL available.",
    )
    story.append(Preformatted(generated_sql, styles["Code"]))

    document.build(story)
    return buffer.getvalue()
