import React, { memo, useMemo } from 'react';

// Memoized Job Card Component for better performance
export const MemoizedJobCard = memo(({ job, onSelect, getStatusColor }) => {
  const handleClick = useMemo(() => () => onSelect(job), [job, onSelect]);
  
  return (
    <div
      onClick={handleClick}
      className={`p-3 bg-slate-800/60 hover:bg-slate-800 rounded-lg cursor-pointer transition-all border-l-4 card-hover ${getStatusColor(job.status)}`}
    >
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs font-mono text-slate-400">{job.job_id}</span>
        <span className="text-xs font-semibold capitalize">{job.status}</span>
      </div>
      <p className="text-sm text-slate-300 truncate">{job.action}</p>
      <p className="text-xs text-slate-500 mt-1">{new Date(job.created_at).toLocaleString()}</p>
    </div>
  );
});

MemoizedJobCard.displayName = 'MemoizedJobCard';

// Memoized Status Info Component
export const MemoizedStatusInfo = memo(({ status }) => {
  const statusInfo = useMemo(() => {
    switch (status) {
      case 'completed': 
        return { 
          color: 'bg-green-500', 
          icon: '✓', 
          textColor: 'text-green-300' 
        };
      case 'failed': 
        return { 
          color: 'bg-red-500', 
          icon: '✗', 
          textColor: 'text-red-300' 
        };
      case 'running': 
        return { 
          color: 'bg-blue-500', 
          icon: '⟳', 
          textColor: 'text-blue-300' 
        };
      default: 
        return { 
          color: 'bg-yellow-500', 
          icon: '⏱', 
          textColor: 'text-yellow-300' 
        };
    }
  }, [status]);

  return statusInfo;
});

MemoizedStatusInfo.displayName = 'MemoizedStatusInfo';

// Performance optimized scroll container
export const OptimizedScrollContainer = memo(({ children, className = '', maxHeight = '28rem' }) => {
  return (
    <div 
      className={`space-y-2 max-h-[${maxHeight}] smooth-scroll pr-2 ${className}`}
      style={{ 
        scrollbarWidth: 'thin',
        scrollbarColor: 'rgba(71, 85, 105, 0.6) transparent'
      }}
    >
      {children}
    </div>
  );
});

OptimizedScrollContainer.displayName = 'OptimizedScrollContainer';

// Debounced input hook for better performance
export const useDebounce = (value, delay) => {
  const [debouncedValue, setDebouncedValue] = React.useState(value);

  React.useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    return () => {
      clearTimeout(handler);
    };
  }, [value, delay]);

  return debouncedValue;
};

// Virtual scrolling hook for large lists
export const useVirtualScroll = (items, itemHeight, containerHeight) => {
  const [scrollTop, setScrollTop] = React.useState(0);
  
  const visibleItems = React.useMemo(() => {
    const startIndex = Math.floor(scrollTop / itemHeight);
    const endIndex = Math.min(
      startIndex + Math.ceil(containerHeight / itemHeight) + 1,
      items.length
    );
    
    return items.slice(startIndex, endIndex).map((item, index) => ({
      ...item,
      index: startIndex + index
    }));
  }, [items, itemHeight, containerHeight, scrollTop]);

  const totalHeight = items.length * itemHeight;
  const offsetY = Math.floor(scrollTop / itemHeight) * itemHeight;

  return {
    visibleItems,
    totalHeight,
    offsetY,
    setScrollTop
  };
};
