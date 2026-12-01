import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import StatusBadge from '@/components/ui/StatusBadge'
import LoginPage from '@/pages/auth/LoginPage'
import ApplyLeave from '@/pages/employee/ApplyLeave'
import MyRequests from '@/pages/employee/MyRequests'
import App from '@/App'
import { ToastProvider } from '@/context/ToastContext'
import * as AuthContextModule from '@/context/AuthContext'
import { apiClient } from '@/api/client'

vi.mock('@/api/client', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
  setAuthTokens: vi.fn(),
  registerAuthFailureHandler: vi.fn(),
}))

function renderWithProviders(ui: React.ReactElement, initialRoute = '/') {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[initialRoute]}>
        <ToastProvider>{ui}</ToastProvider>
      </MemoryRouter>
    </QueryClientProvider>
  )
}

describe('StatusBadge', () => {
  it('renders all leave statuses with proper labels', () => {
    const { rerender } = render(<StatusBadge status="PENDING" />)
    expect(screen.getByText('Pending')).toBeInTheDocument()

    rerender(<StatusBadge status="APPROVED" />)
    expect(screen.getByText('Approved')).toBeInTheDocument()

    rerender(<StatusBadge status="REJECTED" />)
    expect(screen.getByText('Rejected')).toBeInTheDocument()

    rerender(<StatusBadge status="CANCELLED" />)
    expect(screen.getByText('Cancelled')).toBeInTheDocument()
  })
})

describe('LoginPage & Auth Flow', () => {
  const mockLogin = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
    vi.spyOn(AuthContextModule, 'useAuth').mockReturnValue({
      user: null,
      isLoading: false,
      isAuthenticated: false,
      login: mockLogin,
      logout: vi.fn(),
      refreshUser: vi.fn(),
    })
  })

  it('shows validation errors on invalid submit', async () => {
    renderWithProviders(<LoginPage />, '/login')
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))
    await waitFor(() => {
      expect(screen.getByText(/invalid email/i)).toBeInTheDocument()
      expect(screen.getByText(/password is required/i)).toBeInTheDocument()
    })
  })

  it('calls login with credentials when valid', async () => {
    mockLogin.mockResolvedValueOnce({
      id: 'u1',
      email: 'employee@leavepro.demo',
      role: 'EMPLOYEE',
      isActive: true,
    })

    renderWithProviders(<LoginPage />, '/login')
    fireEvent.change(screen.getByPlaceholderText('you@company.com'), {
      target: { value: 'employee@leavepro.demo' },
    })
    fireEvent.change(screen.getByPlaceholderText('••••••••'), {
      target: { value: 'Secret123!' },
    })
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith('employee@leavepro.demo', 'Secret123!')
    })
  })
})

describe('ProtectedRoute', () => {
  it('redirects unauthenticated users to login', () => {
    vi.spyOn(AuthContextModule, 'useAuth').mockReturnValue({
      user: null,
      isLoading: false,
      isAuthenticated: false,
      login: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    })

    renderWithProviders(<App />, '/employee/dashboard')
    expect(screen.getByText(/sign in to your account/i)).toBeInTheDocument()
  })

  it('blocks employee from HR route with Unauthorized page', () => {
    vi.spyOn(AuthContextModule, 'useAuth').mockReturnValue({
      user: {
        id: 'u1',
        email: 'emp@leavepro.demo',
        role: 'EMPLOYEE',
        isActive: true,
      },
      isLoading: false,
      isAuthenticated: true,
      login: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    })

    renderWithProviders(<App />, '/hr/employees')
    expect(screen.getByText(/access denied/i)).toBeInTheDocument()
  })
})

describe('ApplyLeave & MyRequests', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.spyOn(AuthContextModule, 'useAuth').mockReturnValue({
      user: {
        id: 'u1',
        email: 'emp@leavepro.demo',
        role: 'EMPLOYEE',
        isActive: true,
      },
      isLoading: false,
      isAuthenticated: true,
      login: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    })
  })

  it('renders ApplyLeave form and loads leave types', async () => {
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url === '/leave-types') {
        return { data: { success: true, data: { items: [{ id: 'lt1', name: 'Annual Leave', code: 'AL' }] } } }
      }
      return { data: { success: true, data: [] } }
    })

    renderWithProviders(<ApplyLeave />, '/employee/apply')
    await waitFor(() => {
      expect(screen.getByText(/Annual Leave/i)).toBeInTheDocument()
    })
    expect(screen.getByRole('button', { name: /submit/i })).toBeInTheDocument()
  })

  it('renders MyRequests table with leave request rows', async () => {
    vi.mocked(apiClient.get).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          items: [
            {
              id: 'req-1',
              leaveTypeName: 'Annual Leave',
              startDate: '2026-06-01',
              endDate: '2026-06-03',
              workingDays: 3,
              status: 'PENDING',
              reason: 'Family vacation',
              createdAt: '2026-05-20T10:00:00Z',
            },
          ],
          meta: { total: 1, page: 1, pageSize: 10, totalPages: 1 },
        },
      },
    })

    renderWithProviders(<MyRequests />, '/employee/requests')
    await waitFor(() => {
      expect(screen.getByText('Annual Leave')).toBeInTheDocument()
    })
    expect(screen.getAllByText('Pending').length).toBeGreaterThanOrEqual(2)
  })
})
