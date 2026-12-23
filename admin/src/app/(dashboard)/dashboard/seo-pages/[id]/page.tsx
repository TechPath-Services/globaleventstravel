"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { PageHeader } from "@/components/layout/PageHeader";
import { SeoPageForm } from "@/components/forms/SeoPageForm";
import { seoPagesService, type SeoPage } from "@/services/seo-pages.service";
import { useUIStore } from "@/store/ui.store";

export default function EditSeoPage() {
  const params = useParams<{ id: string }>();
  const { addToast } = useUIStore();
  const [page, setPage] = useState<SeoPage | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const id = Number(params?.id);
    if (!id) return;
    seoPagesService
      .getById(id)
      .then(setPage)
      .catch((e) => addToast({ type: "error", message: e.message || "Failed to load SEO page" }))
      .finally(() => setLoading(false));
  }, [params?.id, addToast]);

  if (loading) {
    return <p className="p-6 text-sm text-gray-500">Loading SEO page...</p>;
  }

  if (!page) {
    return <p className="p-6 text-sm text-red-600">SEO page not found.</p>;
  }

  return (
    <div>
      <PageHeader
        title={`Edit: ${page.title}`}
        description={`URL: /${page.slug}`}
        breadcrumbs={[
          { label: "Content" },
          { label: "SEO Pages", href: "/dashboard/seo-pages" },
          { label: page.title },
        ]}
      />
      <SeoPageForm initialData={page} />
    </div>
  );
}
