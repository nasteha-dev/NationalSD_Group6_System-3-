import { useState } from 'react'
import { ChangeRequestModal, SchoolPicker } from './EntityForms'
import { Button, Modal } from './ui'

/** "Add … record" from the cross-school pages: first pick the school, then fill the change-request form. */
export default function AddRecord({ open, onClose, type, title, onDone }) {
  const [school, setSchool] = useState(null)
  const [step, setStep] = useState('pick')
  const close = () => { setSchool(null); setStep('pick'); onClose() }
  if (!open) return null
  if (step === 'form' && school) return <ChangeRequestModal open school={school} type={type} action="CREATE" onClose={close} onDone={onDone} />
  return (
    <Modal open onClose={close} title={title} footer={<><Button variant="secondary" onClick={close}>Cancel</Button><Button disabled={!school} onClick={() => setStep('form')}>Continue</Button></>}>
      <p className="mb-3 text-sm text-slate-600">Choose the school this record belongs to.</p>
      <SchoolPicker value={school} onChange={setSchool} />
    </Modal>
  )
}
