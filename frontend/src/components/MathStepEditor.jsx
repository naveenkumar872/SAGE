/**
 * MathStepEditor – Visual multi-step math editor powered by MathLive.
 *
 * Each step is an independent <math-field> web component.  The parent
 * receives an array of LaTeX strings via onChange(steps: string[]).
 * Rows can be reordered by dragging the ⠿ handle on the left.
 */
import { useEffect, useImperativeHandle, useRef, useCallback, useState } from 'react';
import '../mathlive';

// ─── drag handle icon ───────────────────────────────────────────────────────
function DragHandle({ onMouseDown }) {
  return (
    <div
      onMouseDown={onMouseDown}
      title="Drag to reorder"
      style={{
        cursor: 'grab',
        color: 'var(--ink-300)',
        fontSize: '1rem',
        padding: '0 4px',
        userSelect: 'none',
        flexShrink: 0,
        lineHeight: 1,
        display: 'flex',
        alignItems: 'center',
      }}
    >
      ⠿
    </div>
  );
}

// ─── single editable step row ──────────────────────────────────────────────
function StepRow({
  index, latex, onChange, onRemove, onAddAfter, onFocus, stepResult, readonly,
  isDragOver, dragOverPos, onDragStart, onDragEnter, onDragOver, onDrop, onDragEnd,
  registerStep, onHint, hintLoading,
}) {
  const mfRef = useRef(null);
  useEffect(() => registerStep(index, mfRef), [index, registerStep]);

  // Sync external latex value into the math-field without triggering our own
  // onChange handler (to avoid infinite loops).
  useEffect(() => {
    const mf = mfRef.current;
    if (!mf) return;
    if (mf.getValue('latex') !== latex) {
      mf.setValue(latex, { suppressChangeNotifications: true });
    }
  }, [latex, mfRef]);

  // Wire up MathLive events once the element is mounted.
  useEffect(() => {
    const mf = mfRef.current;
    if (!mf) return;

    const handleInput = () => onChange(index, mf.getValue('latex'));
    const handleFocus = () => onFocus && onFocus(index);

    const handleKeyDown = (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        onAddAfter(index);
      }
      if (e.key === 'Backspace' && mf.getValue('latex') === '' && index > 0) {
        e.preventDefault();
        onRemove(index);
      }
    };

    mf.addEventListener('input', handleInput);
    mf.addEventListener('focus', handleFocus);
    mf.addEventListener('keydown', handleKeyDown);
    return () => {
      mf.removeEventListener('input', handleInput);
      mf.removeEventListener('focus', handleFocus);
      mf.removeEventListener('keydown', handleKeyDown);
    };
  }, [index, mfRef, onChange, onAddAfter, onRemove, onFocus]);

  // Drop-indicator line: show above or below depending on dragOverPos
  const indicatorStyle = {
    position: 'absolute',
    left: 0,
    right: 0,
    height: '2px',
    background: 'var(--color-primary)',
    borderRadius: '2px',
    pointerEvents: 'none',
    zIndex: 10,
  };

  return (
    <div
      className="math-step-row"
      draggable
      onDragStart={onDragStart}
      onDragEnter={onDragEnter}
      onDragOver={onDragOver}
      onDrop={onDrop}
      onDragEnd={onDragEnd}
      style={{
        position: 'relative',
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        padding: '6px 0',
        borderBottom: '1px solid var(--border-light)',
        opacity: isDragOver === 'dragging' ? 0.35 : 1,
        transition: 'opacity 0.15s',
      }}
    >
      {/* drop-indicator above */}
      {isDragOver && dragOverPos === 'above' && (
        <div style={{ ...indicatorStyle, top: 0 }} />
      )}

      {/* drag handle */}
      {!readonly && <DragHandle />}

      <span className="step-index">{index + 1}</span>

      {/* math-field */}
      <math-field
        ref={mfRef}
        aria-label={"Step " + (index + 1)}
        data-verdict={stepResult ? stepResult.valid == null ? "pending" : stepResult.valid ? "correct" : "incorrect" : undefined}
        read-only={readonly ? '' : undefined}
      />

      {/* hint button */}
      {!readonly && onHint && (
        <button
          type="button"
          onClick={() => onHint(index)}
          disabled={hintLoading}
          className="btn btn-outline btn-sm step-hint"
          title="Get AI hint for next step"
        >
          {hintLoading ? '...' : 'Hint'}
        </button>
      )}

      {/* remove button */}
      {!readonly && (
        <button
          type="button"
          onClick={() => onRemove(index)}
          style={{
            background: 'none',
            border: 'none',
            color: 'var(--ink-400)',
            cursor: 'pointer',
            fontSize: '1.1rem',
            padding: '0 4px',
            flexShrink: 0,
            lineHeight: 1,
          }}
          title="Remove step"
        >
          ×
        </button>
      )}

      {/* drop-indicator below */}
      {isDragOver && dragOverPos === 'below' && (
        <div style={{ ...indicatorStyle, bottom: 0 }} />
      )}
    </div>
  );
}

// ─── hint tooltip under a step ────────────────────────────────────────────
function StepHintBox({ hint }) {
  return hint && <p className="row-hint"><strong>Hint</strong> {hint}</p>;
}

function StepFeedback({ result }) {
  if (!result) return null;
  const note = result.feedback || result.error;
  return <div className={result.valid == null ? "row-feedback pending" : result.valid ? "row-feedback valid" : "row-feedback invalid"}>
    <strong>{result.valid == null ? "Needs review" : result.valid ? "✓ Correct" : "× Incorrect"}</strong>
    {note && <span>{note}</span>}
  </div>;
}

export default function MathStepEditor({ steps, onChange, results, onInsertFromKeyboard, activeStepIndex, onActiveStepChange, onStepHint, stepHints, loadingHintIndex }) {
  const [dragState, setDragState] = useState(null);
  const dragIndexRef = useRef(null);
  const stepRefs = useRef([]);
  const registerStep = useCallback((index, field) => {
    const fields = stepRefs.current;
    fields[index] = field;
    return () => { delete fields[index]; };
  }, []);

  const handleStepChange = useCallback((index, latex) => {
    const next = [...steps];
    next[index] = latex;
    onChange(next);
  }, [steps, onChange]);

  const handleAddAfter = useCallback((index) => {
    const next = [...steps];
    next.splice(index + 1, 0, '');
    onChange(next);
    setTimeout(() => {
      stepRefs.current[index + 1]?.current?.focus();
    }, 50);
  }, [steps, onChange]);

  const handleRemove = useCallback((index) => {
    if (steps.length <= 1) { onChange(['']); return; }
    const next = steps.filter((_, i) => i !== index);
    onChange(next);
    const focusIdx = Math.min(index, next.length - 1);
    setTimeout(() => {
      stepRefs.current[focusIdx]?.current?.focus();
    }, 50);
  }, [steps, onChange]);

  const handleAddStep = () => {
    onChange([...steps, '']);
    setTimeout(() => {
      stepRefs.current[steps.length]?.current?.focus();
    }, 50);
  };

  // ── drag handlers ─────────────────────────────────────────────────────────
  const handleDragStart = useCallback((index) => (e) => {
    dragIndexRef.current = index;
    e.dataTransfer.effectAllowed = 'move';
    // Needs a small delay so the drag image is captured before we dim the row
    setTimeout(() => setDragState((s) => ({ ...s, fromIndex: index })), 0);
  }, []);

  const handleDragEnter = useCallback((index) => (e) => {
    e.preventDefault();
    if (dragIndexRef.current === index) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const pos = e.clientY < rect.top + rect.height / 2 ? 'above' : 'below';
    setDragState((s) => ({ ...s, overIndex: index, overPos: pos }));
  }, []);

  const handleDragOver = useCallback((index) => (e) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    const rect = e.currentTarget.getBoundingClientRect();
    const pos = e.clientY < rect.top + rect.height / 2 ? 'above' : 'below';
    setDragState((s) => {
      if (s?.overIndex === index && s?.overPos === pos) return s;
      return { ...s, overIndex: index, overPos: pos };
    });
  }, []);

  const handleDrop = useCallback((dropIndex) => (e) => {
    e.preventDefault();
    const fromIndex = dragIndexRef.current;
    if (fromIndex === null || fromIndex === dropIndex) {
      setDragState(null);
      return;
    }
    const rect = e.currentTarget.getBoundingClientRect();
    const insertAfter = e.clientY >= rect.top + rect.height / 2;

    const next = [...steps];
    const [moved] = next.splice(fromIndex, 1);
    let targetIdx = dropIndex > fromIndex ? dropIndex - 1 : dropIndex;
    if (insertAfter) targetIdx += 1;
    next.splice(targetIdx, 0, moved);

    onChange(next);
    setDragState(null);
    dragIndexRef.current = null;
  }, [steps, onChange]);

  const handleDragEnd = useCallback(() => {
    setDragState(null);
    dragIndexRef.current = null;
  }, []);

  // Insert LaTeX from the keyboard into the currently active step
  useImperativeHandle(onInsertFromKeyboard, () => latex => {
    const mf = stepRefs.current[activeStepIndex ?? 0]?.current;
    if (mf) {
      mf.focus();
      mf.insert(latex, { format: 'latex' });
    }
  }, [activeStepIndex]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 0 }}>
      {steps.map((latex, i) => (
        <div key={i}>
          <StepRow
            index={i}
            latex={latex}
            onChange={handleStepChange}
            onRemove={handleRemove}
            onAddAfter={handleAddAfter}
            onFocus={onActiveStepChange}
            stepResult={results ? results[i] : undefined}
            registerStep={registerStep}
            onHint={onStepHint}
            hintLoading={loadingHintIndex === i}
            isDragOver={
              dragState?.fromIndex === i ? 'dragging' :
              dragState?.overIndex === i ? 'over' : null
            }
            dragOverPos={dragState?.overIndex === i ? dragState.overPos : null}
            onDragStart={handleDragStart(i)}
            onDragEnter={handleDragEnter(i)}
            onDragOver={handleDragOver(i)}
            onDrop={handleDrop(i)}
            onDragEnd={handleDragEnd}
          />
          <StepFeedback result={results ? results[i] : null} />
          <StepHintBox hint={stepHints ? stepHints[i] : null} />
        </div>
      ))}

      <button
        type="button"
        onClick={handleAddStep}
        style={{
          marginTop: '12px',
          background: 'rgba(255,255,255,0.90)',
          border: '1px dashed var(--border-medium)',
          borderRadius: '8px',
          padding: '10px',
          color: 'var(--ink-700)',
          cursor: 'pointer',
          fontSize: '0.85rem',
          fontFamily: 'var(--font-body)',
          fontWeight: 700,
          textAlign: 'center',
          transition: 'all 0.15s',
        }}
        onMouseEnter={e => e.currentTarget.style.borderColor = 'var(--color-primary)'}
        onMouseLeave={e => e.currentTarget.style.borderColor = 'var(--border-medium)'}
      >
        + Add step <span className="step-shortcut">or press Enter</span>
      </button>
    </div>
  );
}
