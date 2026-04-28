// backend.ts (ALL-IN-ONE FILE)

import { serve } from "https://deno.land/std/http/server.ts"
import { createClient } from "https://esm.sh/@supabase/supabase-js"

// ENV (replace with your values if testing locally)
const SUPABASE_URL = "YOUR_URL"
const SUPABASE_KEY = "YOUR_SERVICE_ROLE_KEY"

const supabase = createClient(SUPABASE_URL, SUPABASE_KEY)

serve(async (req) => {
  const url = new URL(req.url)
  const path = url.pathname

  // ================= ANALYZE SURVEY =================
  if (path === "/analyze-survey") {
    const { surveyText, locationName } = await req.json()

    let category = "other"
    let urgencyScore = 5
    let affectedPeople = 20
    let requiredSkills = ["general"]

    const text = surveyText.toLowerCase()

    if (text.includes("food")) {
      category = "food"
      urgencyScore = 8
      affectedPeople = 100
      requiredSkills = ["logistics"]
    }

    if (text.includes("medical") || text.includes("health")) {
      category = "health"
      urgencyScore = 9
      affectedPeople = 50
      requiredSkills = ["doctor", "nurse"]
    }

    return new Response(JSON.stringify({
      title: `${category} need in ${locationName}`,
      category,
      urgencyScore,
      affectedPeople,
      requiredSkills,
      summary: surveyText.slice(0, 150)
    }), { headers: { "Content-Type": "application/json" } })
  }

  // ================= MATCH VOLUNTEERS =================
  if (path === "/match-volunteers") {
    const { needId } = await req.json()

    const { data: need } = await supabase
      .from("community_needs")
      .select("*")
      .eq("id", needId)
      .single()

    const { data: volunteers } = await supabase
      .from("volunteer_profiles")
      .select("*")
      .eq("active", true)

    const matches = volunteers.map(v => {
      let score = 0

      if (v.skills?.some(s => need.required_skills?.includes(s))) score += 50
      if (v.home_area === need.area) score += 30
      if (v.availability === "flexible") score += 20

      score += (need.urgency_score || 1) * 2

      return {
        volunteer_id: v.id,
        name: v.full_name,
        score
      }
    })

    matches.sort((a, b) => b.score - a.score)

    return new Response(JSON.stringify(matches.slice(0, 5)), {
      headers: { "Content-Type": "application/json" }
    })
  }

  // ================= ASSIGN VOLUNTEER =================
  if (path === "/assign-volunteer") {
    const { needId, volunteerId } = await req.json()

    const { error } = await supabase.from("assignments").insert({
      need_id: needId,
      volunteer_id: volunteerId,
      status: "assigned"
    })

    if (error) {
      return new Response(JSON.stringify({ error: error.message }), { status: 400 })
    }

    await supabase
      .from("community_needs")
      .update({ status: "assigned" })
      .eq("id", needId)

    return new Response(JSON.stringify({ message: "Assigned successfully" }), {
      headers: { "Content-Type": "application/json" }
    })
  }

  // ================= DEFAULT =================
  return new Response("Invalid route", { status: 404 })
})