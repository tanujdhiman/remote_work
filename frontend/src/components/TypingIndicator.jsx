export default function TypingIndicator() {
  return (
    <div className="flex items-center gap-2 p-2">
      <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center">
  <img src="/interactly.jpg" alt="Interactly AI" className="w-full h-full rounded-full" />
      </div>
      <div className="bg-gray-200 rounded-full px-4 py-2 flex items-center gap-1">
        <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-75"></span>
        <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-150"></span>
        <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-300"></span>
      </div>
    </div>
  );
}
