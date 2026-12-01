import { useEffect } from 'react'
import { useNavigate, useParams, Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { useEmployee, useEmployees, useUpdateEmployee } from '@/hooks/useEmployees'
import { useDepartments, useDesignations } from '@/hooks/useOrganization'
import { useToast } from '@/context/ToastContext'
import { extractErrorMessage } from '@/lib/utils'
import { ArrowLeft, Loader2 } from 'lucide-react'
import type { EmploymentStatus, UserRole } from '@/types'

interface FormValues {
  firstName: string
  lastName: string
  phone: string
  emergencyContact: string
  address: string
  dateOfJoining: string
  employmentStatus: EmploymentStatus
  departmentId: string
  designationId: string
  managerId: string
  role: UserRole
}

export default function EditEmployee() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { toast } = useToast()
  const { data: employee, isLoading, isError } = useEmployee(id)
  const updateMutation = useUpdateEmployee()
  const { data: depts } = useDepartments({ page_size: 100 })
  const { data: designations } = useDesignations({ page_size: 100 })
  const { data: employees } = useEmployees({ page_size: 100 })

  const { register, handleSubmit, reset, formState: { isSubmitting } } = useForm<FormValues>()

  useEffect(() => {
    if (employee) {
      reset({
        firstName: employee.firstName,
        lastName: employee.lastName,
        phone: employee.phone ?? '',
        emergencyContact: employee.emergencyContact ?? '',
        address: employee.address ?? '',
        dateOfJoining: employee.dateOfJoining.slice(0, 10),
        employmentStatus: employee.employmentStatus,
        departmentId: employee.departmentId,
        designationId: employee.designationId,
        managerId: employee.managerId ?? '',
        role: employee.role,
      })
    }
  }, [employee, reset])

  const onSubmit = async (values: FormValues) => {
    if (!id) return
    try {
      await updateMutation.mutateAsync({
        id,
        data: {
          ...values,
          managerId: values.managerId || null,
        },
      })
      toast({ title: 'Employee updated', variant: 'success' })
      navigate('/hr/employees')
    } catch (err) {
      toast({ title: 'Update failed', description: extractErrorMessage(err), variant: 'error' })
    }
  }

  if (isLoading) return <div className="p-8 text-sm text-slate-500">Loading employee...</div>
  if (isError || !employee) return <div className="p-8 text-sm text-red-600">Employee not found.</div>

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/hr/employees" className="p-2 rounded-lg border border-slate-200 hover:bg-slate-100">
          <ArrowLeft className="h-4 w-4 text-slate-600" />
        </Link>
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Edit Employee</h2>
          <p className="text-slate-500 text-sm">{employee.employeeCode} — {employee.email}</p>
        </div>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-xl border border-slate-200 p-6 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">First Name</label>
            <input {...register('firstName', { required: true })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Last Name</label>
            <input {...register('lastName', { required: true })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Role</label>
            <select {...register('role')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white">
              <option value="EMPLOYEE">Employee</option>
              <option value="MANAGER">Manager</option>
              <option value="HR_ADMIN">HR Admin</option>
              <option value="SUPER_ADMIN">Super Admin</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Employment Status</label>
            <select {...register('employmentStatus')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white">
              <option value="ACTIVE">Active</option>
              <option value="ON_LEAVE">On Leave</option>
              <option value="INACTIVE">Inactive</option>
              <option value="TERMINATED">Terminated</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Department</label>
            <select {...register('departmentId')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white">
              {depts?.items.map((d) => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Designation</label>
            <select {...register('designationId')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white">
              {designations?.items.map((d) => (
                <option key={d.id} value={d.id}>{d.title}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Reporting Manager</label>
            <select {...register('managerId')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white">
              <option value="">None</option>
              {employees?.items
                .filter((e) => e.id !== id)
                .map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.firstName} {e.lastName} ({e.employeeCode})
                  </option>
                ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Date of Joining</label>
            <input type="date" {...register('dateOfJoining')} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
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
            Save Changes
          </button>
        </div>
      </form>
    </div>
  )
}
