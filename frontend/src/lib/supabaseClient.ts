import { createClient } from '@supabase/supabase-js';

// We rely on env variables. 
// For now, if missing, we might use placeholders or fail gracefully.
const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL || '';
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || '';

export const supabase = createClient(supabaseUrl, supabaseAnonKey);
