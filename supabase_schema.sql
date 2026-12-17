-- PLDC Learning Hub – cấu trúc cơ sở dữ liệu Supabase
-- Chạy trong Supabase Dashboard > SQL Editor > New query > Run.
-- Mỗi người dùng có đúng 1 dòng tiến độ; Row Level Security bảo đảm
-- không ai đọc hoặc sửa được dữ liệu của người khác.

create table if not exists public.progress (
  user_id    uuid primary key references auth.users(id) on delete cascade,
  data       jsonb not null,
  updated_at timestamptz not null default now()
);

alter table public.progress enable row level security;

drop policy if exists "Xem tiến độ của chính mình" on public.progress;
create policy "Xem tiến độ của chính mình" on public.progress
  for select using (auth.uid() = user_id);

drop policy if exists "Tạo tiến độ của chính mình" on public.progress;
create policy "Tạo tiến độ của chính mình" on public.progress
  for insert with check (auth.uid() = user_id);

drop policy if exists "Cập nhật tiến độ của chính mình" on public.progress;
create policy "Cập nhật tiến độ của chính mình" on public.progress
  for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "Xóa tiến độ của chính mình" on public.progress;
create policy "Xóa tiến độ của chính mình" on public.progress
  for delete using (auth.uid() = user_id);
