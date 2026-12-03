import React from "react";
import { Modal } from "./UI";
export default function ConfirmDialog({ open, title, message, onConfirm, onCancel }) {
  return (
    <Modal open={open} onClose={onCancel} title={title} maxWidth="max-w-md">
      <p className="text-sm text-slate-600 mb-5">{message}</p>
      <div className="flex justify-end gap-2">
        <button onClick={onCancel} className="px-4 py-2 text-xs font-semibold border rounded-lg">Cancel</button>
        <button onClick={onConfirm} className="px-4 py-2 text-xs font-semibold bg-red-600 text-white rounded-lg">Confirm</button>
      </div>
    </Modal>
  );
}
