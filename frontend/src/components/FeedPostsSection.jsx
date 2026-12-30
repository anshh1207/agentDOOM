import { useState } from "react";
import { Bookmark, Flag, Send, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { BadgePill } from "./BadgePill";

export function FeedPostsSection({
  currentUser,
  posts,
  savedPostsOnly = false,
  onReloadPosts,
}) {
  const [content, setContent] = useState("");
  const [mediaUrl, setMediaUrl] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [reportTarget, setReportTarget] = useState(null);
  const [reportReason, setReportReason] = useState("");
  const [feedback, setFeedback] = useState("");

  const handleCreatePost = async (e) => {
    e.preventDefault();
    if (!content.trim()) return;
    setSubmitting(true);
    setFeedback("");
    try {
      await api.createPost({
        content: content.trim(),
        media_url: mediaUrl.trim() || null,
      });
      setContent("");
      setMediaUrl("");
      await onReloadPosts();
    } catch (err) {
      setFeedback(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleSave = async (post) => {
    try {
      if (post.is_saved) {
        await api.unsavePost(post.post_id);
      } else {
        await api.savePost(post.post_id);
      }
      await onReloadPosts();
    } catch (err) {
      setFeedback(err.message);
    }
  };

  const handleDelete = async (postId) => {
    try {
      await api.deletePost(postId);
      await onReloadPosts();
    } catch (err) {
      setFeedback(err.message);
    }
  };

  const handleReportSubmit = async (e) => {
    e.preventDefault();
    if (!reportTarget || reportReason.trim().length < 5) return;
    try {
      await api.reportUser({
        reported_user_id: reportTarget.author_id,
        reason: reportReason.trim(),
      });
      setReportTarget(null);
      setReportReason("");
      setFeedback("Report submitted to the Admin moderation team.");
    } catch (err) {
      setFeedback(err.message);
    }
  };

  return (
    <div className="space-y-4">
      {!savedPostsOnly && (
        <form
          onSubmit={handleCreatePost}
          className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm"
        >
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white">
              {currentUser?.role === "Administration"
                ? "Share a Company Update"
                : "Share a Career or Skill Post"}
            </h3>
            <span className="rounded-full bg-pink-500/15 px-2.5 py-0.5 text-[11px] font-medium text-pink-300 ring-1 ring-inset ring-pink-500/30">
              {currentUser?.role === "Administration"
                ? "Company_Update"
                : "Employee_Post"}
            </span>
          </div>
          <textarea
            rows={3}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder={
              currentUser?.role === "Administration"
                ? "Announce new openings, engineering culture, or company milestones..."
                : "Share a project launch, certification, or interview tip..."
            }
            className="mt-3 w-full rounded-lg border border-zinc-800 bg-zinc-950 p-3 text-sm text-zinc-100 placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
          />
          <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2">
            <input
              type="text"
              value={mediaUrl}
              onChange={(e) => setMediaUrl(e.target.value)}
              placeholder="Optional media/article URL"
              className="w-full sm:w-72 rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-zinc-100 placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={submitting || !content.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-4 py-2 text-xs font-semibold text-white hover:from-pink-500 hover:to-rose-400 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              Publish Post
            </button>
          </div>
        </form>
      )}

      {feedback && (
        <div className="rounded-lg border border-pink-500/30 bg-pink-500/15 px-4 py-2 text-xs font-medium text-pink-200">
          {feedback}
        </div>
      )}

      {posts.length === 0 ? (
        <div className="rounded-xl border border-dashed border-zinc-700 bg-zinc-900 p-8 text-center text-xs text-zinc-400">
          {savedPostsOnly
            ? "No saved posts yet. Bookmark posts from the community feed."
            : "No posts yet. Be the first to share an update!"}
        </div>
      ) : (
        <div className="space-y-3">
          {posts.map((post) => {
            const isMine = post.author_id === currentUser?.user_id;
            return (
              <article
                key={post.post_id}
                className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-white">
                        {post.company_name || post.author_name}
                      </span>
                      <span className="rounded bg-pink-500/15 px-2 py-0.5 text-[11px] font-medium text-pink-300">
                        {post.post_type === "Company_Update"
                          ? "Company Update"
                          : "Member Post"}
                      </span>
                      {post.badge_type && post.badge_type !== "None" && (
                        <BadgePill badgeType={post.badge_type} />
                      )}
                    </div>
                    <p className="mt-0.5 text-[11px] text-zinc-500">
                      {new Date(post.created_at).toLocaleString()}
                    </p>
                  </div>

                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleToggleSave(post)}
                      className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs font-medium ${
                        post.is_saved
                          ? "border-pink-500/40 bg-pink-500/15 text-pink-300"
                          : "border-zinc-700 text-zinc-300 hover:border-pink-500/40"
                      }`}
                    >
                      <Bookmark className="h-3.5 w-3.5" />
                      {post.is_saved ? "Saved" : "Save"}
                    </button>

                    {isMine ? (
                      <button
                        type="button"
                        onClick={() => handleDelete(post.post_id)}
                        className="rounded-lg border border-rose-500/30 p-1.5 text-rose-400 hover:bg-rose-500/15"
                        title="Delete post"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setReportTarget(post)}
                        className="rounded-lg border border-zinc-700 p-1.5 text-zinc-400 hover:border-rose-500/40 hover:text-rose-400"
                        title="Report user"
                      >
                        <Flag className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>

                <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-zinc-200">
                  {post.content}
                </p>

                {post.media_url && (
                  <a
                    href={post.media_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-2 inline-block text-xs font-medium text-pink-400 underline"
                  >
                    {post.media_url}
                  </a>
                )}
              </article>
            );
          })}
        </div>
      )}

      {reportTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <form
            onSubmit={handleReportSubmit}
            className="w-full max-w-md rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-2xl"
          >
            <h4 className="text-sm font-bold text-white">
              Report {reportTarget.company_name || reportTarget.author_name}
            </h4>
            <p className="mt-1 text-xs text-zinc-400">
              Describe why this account violates community or hiring policies.
            </p>
            <textarea
              rows={3}
              required
              minLength={5}
              value={reportReason}
              onChange={(e) => setReportReason(e.target.value)}
              placeholder="Reason for reporting (min 5 characters)..."
              className="mt-3 w-full rounded-lg border border-zinc-800 bg-zinc-950 p-2.5 text-sm text-zinc-100 placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
            />
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setReportTarget(null)}
                className="rounded-lg border border-zinc-700 px-3 py-1.5 text-xs font-semibold text-zinc-300"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-500"
              >
                Submit Report
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
