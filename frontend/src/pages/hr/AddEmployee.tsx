import { useNavigate, Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useCreateEmployee, useEmployees } from '@/hooks/useEmployees'
import { useDepartments, useDesignations } from '@/hooks/useOrganization'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { ArrowLeft, Loader2 } from 'lucide-react'

const schema = z.object({
  email: z.string().email('Valid email required'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  role: z.enum(['EMPLOYEE', 'MANAGER', 'HR_ADMIN', 'SUPER_ADMIN']),
  employeeCode: z.string().min(2, 'Employee code required'),
  firstName: z.string().min(1, 'First name required'),
  lastName: z.string().min(1, 'Last name required'),
  phone: z.string().optional(),
  emergencyContact: z.string().optional(),
  address: z.string().optional(),
  dateOfJoining: z.string().min(1, 'Joining date required'),
  departmentId: z.string().min(1, 'Department required'),
  designationId: z.string().min(1, 'Designation required'),
  managerId: z.string().optional(),
})

type FormData = z.infer<typeof schema>

export default function AddEmployee() {
  const navigate = useNavigate()
  const { toast } = useToast()
  const createMutation = useCreateEmployee()
  const { data: depts } = useDepartments({ page_size: 100 })
  const { data: designations } = useDesignations({ page_size: 100 })
  const { data: employees } = useEmployees({ page_size: 100 })

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      role: 'EMPLOYEE',
      dateOfJoining: new Date().toISOString().slice(0, 10),
    },
  })

  const onSubmit = async (values: FormData) => {
    try {
      await createMutation.mutateAsync({
        ...values,
        managerId: values.managerId || null,
      })
      toast({ title: 'Employee created', variant: 'success' })
      navigate('/hr/employees')
    } catch (err) {
      toast({ title: 'Creation failed', description: extractErrorMessage(err), variant: 'error' })
    }
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/hr/employees" className="p-2 rounded-lg border border-slate-200 hover:bg-slate-100">
          <ArrowLeft className="h-4 w-4 text-slate-600" />
        </Link>
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Add Employee</h2>
          <p className="text-slate-500 text-sm">Create a new user account and employee profile.</p>
        </div>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-xl border border-slate-200 p-6 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">First Name *</label>
            <input {...register('firstName')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            {errors.firstName && <p className="text-xs text-red-600 mt-1">{errors.firstName.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Last Name *</label>
            <input {...register('lastName')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            {errors.lastName && <p className="text-xs text-red-600 mt-1">{errors.lastName.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Email *</label>
            <input type="email" {...register('email')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            {errors.email && <p className="text-xs text-red-600 mt-1">{errors.email.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Initial Password *</label>
            <input type="password" {...register('password')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            {errors.password && <p className="text-xs text-red-600 mt-1">{errors.password.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Employee Code *</label>
            <input {...register('employeeCode')} placeholder="EMP-011" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            {errors.employeeCode && <p className="text-xs text-red-600 mt-1">{errors.employeeCode.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Role *</label>
            <select {...register('role')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white">
              <option value="EMPLOYEE">Employee</option>
              <option value="MANAGER">Manager</option>
              <option value="HR_ADMIN">HR Admin</option>
              <option value="SUPER_ADMIN">Super Admin</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Department *</label>
            <select {...register('departmentId')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white">
              <option value="">Select department</option>
              {depts?.items.map((d) => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
            {errors.departmentId && <p className="text-xs text-red-600 mt-1">{errors.departmentId.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Designation *</label>
            <select {...register('designationId')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white">
              <option value="">Select designation</option>
              {designations?.items.map((d) => (
                <option key={d.id} value={d.id}>{d.title}</option>
              ))}
            </select>
            {errors.designationId && <p className="text-xs text-red-600 mt-1">{errors.designationId.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Reporting Manager</label>
            <select {...register('managerId')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white">
              <option value="">None</option>
              {employees?.items.map((e) => (
                <option key={e.id} value={e.id}>
                  {e.firstName} {e.lastName} ({e.employeeCode})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Date of Joining *</label>
            <input type="date" {...register('dateOfJoining')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            {errors.dateOfJoining && <p className="text-xs text-red-600 mt-1">{errors.dateOfJoining.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Phone</label>
            <input {...register('phone')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Emergency Contact</label>
            <input {...register('emergencyContact')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Address</label>
          <textarea rows={2} {...register('address')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        </div>

        <div className="flex justify-end gap-3 pt-2">
          <Link to="/hr/employees" className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
            Cancel
          </Link>
          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
            Create Employee
          </button>
        </div>
      </form>
    </div>
  )
}
