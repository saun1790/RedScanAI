import { NextRequest, NextResponse } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth'
import { prisma } from '@/lib/prisma'

export async function POST(request: NextRequest) {
  try {
    const session = await getServerSession(authOptions)

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      )
    }

    const user = await prisma.user.findUnique({
      where: { email: session.user.email },
    })

    if (!user) {
      return NextResponse.json(
        { error: 'User not found' },
        { status: 404 }
      )
    }

    const reportData = await request.json()

    // Forward request to backend
    const backendResponse = await fetch('http://localhost:8000/reports/export-consolidated-pdf', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(reportData),
    })

    if (!backendResponse.ok) {
      return NextResponse.json(
        { error: 'Failed to generate consolidated PDF' },
        { status: backendResponse.status }
      )
    }

    // Get PDF blob from backend
    const pdfBlob = await backendResponse.blob()

    // Return PDF with proper headers
    return new NextResponse(pdfBlob, {
      status: 200,
      headers: {
        'Content-Type': 'application/pdf',
        'Content-Disposition': `attachment; filename="consolidated-security-report-${reportData.time_range}.pdf"`,
      },
    })
  } catch (error) {
    console.error('Consolidated PDF export error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
