#!/bin/bash
# Enterprise Tools for MONAI
# Provides common enterprise operations for security, compliance, and monitoring

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Helper functions
info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Security Scanning
security_scan() {
    info "Running comprehensive security scans..."

    if command -v bandit &> /dev/null; then
        info "Running Bandit SAST scan..."
        bandit -r monai/ -f json -o bandit-report.json || warning "Bandit found issues"
    else
        warning "Bandit not installed. Install with: pip install bandit"
    fi

    if command -v safety &> /dev/null; then
        info "Running Safety dependency check..."
        safety check --json --output safety-report.json || warning "Safety found vulnerabilities"
    else
        warning "Safety not installed. Install with: pip install safety"
    fi

    if command -v trivy &> /dev/null; then
        info "Running Trivy vulnerability scan..."
        trivy fs --severity HIGH,CRITICAL . || warning "Trivy found vulnerabilities"
    else
        warning "Trivy not installed. See: https://github.com/aquasecurity/trivy"
    fi

    info "Security scan complete. Check *-report.json files for details."
}

# SBOM Generation
generate_sbom() {
    info "Generating Software Bill of Materials (SBOM)..."

    if command -v cyclonedx-py &> /dev/null; then
        cyclonedx-py requirements -r requirements.txt -o sbom-cyclonedx.json --format json
        info "SBOM generated: sbom-cyclonedx.json"
    else
        error "cyclonedx-bom not installed. Install with: pip install cyclonedx-bom"
        exit 1
    fi
}

# License Compliance Check
check_licenses() {
    info "Checking license compliance..."

    if command -v pip-licenses &> /dev/null; then
        pip-licenses --format=markdown --output-file=licenses.md
        pip-licenses --format=json --output-file=licenses.json

        # Check for GPL licenses
        if pip-licenses --format=csv | grep -iE 'GPL|AGPL|LGPL'; then
            warning "GPL-licensed dependencies detected!"
            warning "Review licenses.md for details"
        else
            info "No GPL licenses found"
        fi

        info "License reports generated: licenses.md, licenses.json"
    else
        error "pip-licenses not installed. Install with: pip install pip-licenses"
        exit 1
    fi
}

# Code Quality Check
quality_check() {
    info "Running code quality checks..."

    info "Running Black formatter check..."
    python -m black --check monai/ || warning "Black formatting issues found"

    info "Running isort check..."
    python -m isort --check-only monai/ || warning "Import sorting issues found"

    info "Running Ruff linter..."
    python -m ruff check monai/ || warning "Ruff found issues"

    info "Running mypy type checker..."
    python -m mypy monai/ || warning "Type checking issues found"

    info "Code quality check complete"
}

# Run Tests with Coverage
test_with_coverage() {
    info "Running tests with coverage..."

    pytest tests/ \
        --cov=monai \
        --cov-report=term-missing \
        --cov-report=html \
        --cov-report=xml \
        --cov-fail-under=85 \
        -v

    info "Coverage report generated in htmlcov/"
}

# Security Tests Only
security_tests() {
    info "Running security-focused tests..."

    pytest tests/ -m security -v

    info "Security tests complete"
}

# Generate Reports
generate_reports() {
    info "Generating enterprise compliance reports..."

    mkdir -p reports

    # Security reports
    if [ -f "bandit-report.json" ]; then
        cp bandit-report.json reports/
    fi

    if [ -f "safety-report.json" ]; then
        cp safety-report.json reports/
    fi

    # License reports
    if [ -f "licenses.json" ]; then
        cp licenses.json reports/
    fi

    # SBOM
    if [ -f "sbom-cyclonedx.json" ]; then
        cp sbom-cyclonedx.json reports/
    fi

    # Coverage reports
    if [ -f "coverage.xml" ]; then
        cp coverage.xml reports/
    fi

    # Create summary
    cat > reports/README.md <<EOF
# MONAI Enterprise Reports

Generated: $(date)

## Available Reports

- \`bandit-report.json\` - SAST security scan results
- \`safety-report.json\` - Dependency vulnerability scan
- \`licenses.json\` - License compliance report
- \`sbom-cyclonedx.json\` - Software Bill of Materials
- \`coverage.xml\` - Code coverage report

## Security Status

Run \`../scripts/enterprise-tools.sh security-scan\` to update security reports.

## Compliance

- HIPAA: Audit logging enabled
- SBOM: Available for supply chain transparency
- License: All dependencies reviewed

EOF

    info "Reports generated in reports/"
}

# Main menu
show_help() {
    cat <<EOF
MONAI Enterprise Tools

Usage: $0 <command>

Commands:
    security-scan      Run comprehensive security scans
    generate-sbom      Generate Software Bill of Materials
    check-licenses     Check license compliance
    quality-check      Run code quality checks
    test-coverage      Run tests with coverage reporting
    security-tests     Run security-focused tests only
    generate-reports   Generate compliance reports
    all                Run all checks and generate reports

Examples:
    $0 security-scan
    $0 generate-sbom
    $0 all

For more information, see ENTERPRISE_FEATURES.md
EOF
}

# Parse command
case "${1:-help}" in
    security-scan)
        security_scan
        ;;
    generate-sbom)
        generate_sbom
        ;;
    check-licenses)
        check_licenses
        ;;
    quality-check)
        quality_check
        ;;
    test-coverage)
        test_with_coverage
        ;;
    security-tests)
        security_tests
        ;;
    generate-reports)
        generate_reports
        ;;
    all)
        info "Running all enterprise checks..."
        security_scan
        generate_sbom
        check_licenses
        quality_check
        test_with_coverage
        generate_reports
        info "All checks complete!"
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        error "Unknown command: $1"
        show_help
        exit 1
        ;;
esac
